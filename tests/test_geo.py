"""Two independent synthetic survey extracts for native Blender and Three.js loaders."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from .three_runtime import requires_three
else:
    from three_runtime import requires_three

ROOT = Path(__file__).resolve().parents[1]
GEO = ROOT / "skills/realistic/scripts/geo"
BLENDER = os.environ.get("BLENDER") or shutil.which("blender")
# Horizontal displacements measured independently with PROJ cct cart + topocentric.
CHECKS = [(9.0526421, 11.0953127, 12), (9.1730288, 11.0933223, 12)]


class Survey(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.sites = [self.make_site(139.76, 35.68), self.make_site(-58.37, -34.60)]

    def make_site(self, lon, lat):
        path = self.root / str(lon)
        path.mkdir()
        a, b = lon + .0001, lat + .0001
        (path / "ways.osm").write_text(f"""<osm>
          <node id="1" lon="{lon}" lat="{lat}"/><node id="2" lon="{lon}" lat="{b}"/>
          <node id="3" lon="{a}" lat="{b}"/><node id="4" lon="{a}" lat="{lat}"/>
          <way id="5"><tag k="building" v="yes"/><tag k="height" v="12 m"/>
          <nd ref="1"/><nd ref="2"/><nd ref="3"/><nd ref="4"/><nd ref="1"/></way>
          <way id="6"><tag k="railway" v="rail"/><nd ref="1"/><nd ref="3"/></way>
        </osm>""")
        (path / "walls.gml").write_text(f"""<g:Polygon xmlns:g="http://www.opengis.net/gml" g:id="wall">
          <g:exterior><g:LinearRing><g:posList srsDimension="3">
          {lat} {lon} 31 {lat} {a} 31 {lat} {a} 43 {lat} {lon} 43 {lat} {lon} 31
          </g:posList></g:LinearRing></g:exterior></g:Polygon>""")
        (path / "cloud.xyz").write_text(f"{lon} {lat} 31\n{lon} {lat} 40\n{a} {b} 43\n")
        subprocess.run([sys.executable, GEO / "align.py", "--origin", str(lon), str(lat), "31",
                        "--osm", "ways.osm", "--city", "walls.gml", "--city-order", "yx",
                        "--city-crs", "EPSG:4326", "--lidar", "cloud.xyz", "--stride", "2",
                        "--lidar-crs", "EPSG:4326", "--lidar-order", "xy", "--out", "site.json"],
                       cwd=path, check=True, capture_output=True)
        return path / "site.json"

    def test_agreement(self):
        for site in self.sites:
            building, track, wall, cloud = json.loads(site.read_text())["objects"]
            self.assertEqual(track["vertices"][0], [0,0,0])
            x,y,z = cloud["vertices"][1]
            self.assertTrue(8 < x < 10 and 11 < y < 12 and z == 12)
            self.assertEqual(wall["name"], "surface-wall")
            self.assertIn([x,y,12], building["vertices"])
            self.assertEqual([x,y,0], track["vertices"][1])
            self.assertIn(wall["vertices"][2], building["vertices"])

    def test_guardrails(self):
        for args in [[], ["--lidar-order", "yx", "--lidar-crs", "EPSG:4326"],
                     ["--stride", "0"]]:
            result = subprocess.run([sys.executable, GEO / "align.py", "--origin", "139.76",
                                      "35.68", "31", "--lidar", "cloud.xyz", "--out", "bad.json", *args],
                                     cwd=self.sites[0].parent, capture_output=True)
            self.assertEqual(result.returncode, 2)
            self.assertFalse((self.sites[0].parent / "bad.json").exists())

    def test_utf8_csv_with_bom_and_crlf(self):
        path = self.root / "survey test.csv"
        path.write_bytes("139.76,35.68,31 # façade\r\n139.76,35.68,43\r\n".encode("utf-8-sig"))
        subprocess.run(
            [sys.executable, GEO / "align.py", "--origin", "139.76", "35.68", "31",
             "--lidar", path.name, "--lidar-order", "xy", "--lidar-crs", "EPSG:4326",
             "--out", "survey.json"], cwd=self.root, check=True, capture_output=True,
        )
        cloud = json.loads((self.root / "survey.json").read_bytes())["objects"][0]
        self.assertEqual(cloud["vertices"], [[0, 0, 0], [0, 0, 12]])

    def test_missing_and_invalid_heights(self):
        base = self.sites[0].parent
        osm = (base / "ways.osm").read_text()
        height = '<tag k="height" v="12 m"/>'
        for value in ("", "0", "nan", "20 ft", "-1", None):
            replacement = height.replace("12 m", value) if value is not None else ""
            (base / "custom.osm").write_text(osm.replace(height, replacement))
            result = subprocess.run([sys.executable, GEO / "align.py", "--origin", "139.76",
                                     "35.68", "31", "--osm", "custom.osm", "--out", "custom.json"],
                                    cwd=base, capture_output=True)
            self.assertEqual(result.returncode, 0 if value is None else 2)
        outline = json.loads((base / "custom.json").read_text())["objects"][0]
        self.assertEqual(outline["kind"], "line")
        self.assertEqual(outline["faces"], [])

    def test_reject_blocked_openings(self):
        base = self.sites[0].parent
        wall = (base / "walls.gml").read_text()
        (base / "hole.gml").write_text(wall.replace("</g:Polygon>", "<g:interior/></g:Polygon>"))
        result = subprocess.run([sys.executable, GEO / "align.py", "--origin", "139.76",
                                 "35.68", "31", "--city", "hole.gml", "--city-order", "yx",
                                 "--city-crs", "EPSG:4326", "--out", "bad.json"],
                                cwd=base, capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"holes", result.stderr)

    @requires_three
    def test_three(self):
        script = """
import * as T from 'three';
import {loadSite, checkControl} from './skills/realistic/scripts/geo/load_site.mjs';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const checks = JSON.parse(process.argv[1]);
for (const [i,path] of process.argv.slice(2).entries()) {
  const [house, rail, wall, scan] = loadSite(T,JSON.parse(fs.readFileSync(path))).children;
  assert.ok(rail.isLine && scan.isPoints && house.isMesh);
  assert.equal(house.geometry.attributes.position.count, 36);
  assert.equal(wall.geometry.attributes.position.count, 6);
  assert.equal(house.geometry.attributes.normal.getY(0), -1);
  assert.equal(house.geometry.attributes.normal.getY(6), 1);
  assert.equal(scan.geometry.attributes.position.getY(1), 12);
  assert.ok(rail.geometry.attributes.position.getZ(1) < -11);
  assert.ok(checkControl(scan, 1, checks[i], .001) < .001);
  scan.parent.position.z += .1;
  assert.throws(() => checkControl(scan, 1, checks[i], .001), /Control error/);
}
"""
        subprocess.run(["node", "--input-type=module", "-e", script, json.dumps(CHECKS),
                        *self.sites], check=True, cwd=ROOT)

    @unittest.skipUnless(BLENDER, "set BLENDER to a Blender executable")
    def test_blender(self):
        expr = f"""import sys
sys.path.insert(0,{str(GEO)!r})
from load_site import load_site, check_control
for path, expected in zip({list(map(str, self.sites))!r}, {CHECKS!r}):
    house, rail, wall, scan = load_site(path).objects
    assert len(house.data.polygons)==6 and len(wall.data.polygons)==1
    assert len(rail.data.edges)==1 and len(scan.data.vertices)==2
    assert scan.data.vertices[1].co.z==12
    assert house.data.polygons[1].normal.z > .999
    assert check_control(scan, 1, expected, .001) < .001
    scan.location.y += .1
    try:
        check_control(scan, 1, expected, .001)
    except ValueError as exc:
        assert "Control error" in str(exc)
    else:
        raise AssertionError("missed shifted survey")
print("SURVEY_OK")"""
        result = subprocess.run([BLENDER, "-b", "--factory-startup", "--disable-autoexec",
                                 "--python-exit-code", "2", "--python-expr", expr],
                                capture_output=True, text=True, timeout=45)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        self.assertIn("SURVEY_OK", result.stdout)

    @unittest.skipUnless(importlib.util.find_spec("laspy") and importlib.util.find_spec("pyproj"),
                         "optional laspy and pyproj")
    def test_las(self):
        import laspy
        import numpy as np
        from pyproj import Transformer
        lon, lat = 139.76, 35.68
        x,y = Transformer.from_crs("EPSG:4326", "EPSG:32654", always_xy=True).transform(lon,lat)
        header = laspy.LasHeader()
        header.offsets = np.array([x,y,0])
        scan = laspy.LasData(header)
        scan.xyz = np.array([[x,y,32], [x+1,y,44]])
        scan.write(self.root / "tile.las")
        subprocess.run([sys.executable, GEO / "align.py", "--origin", str(lon), str(lat), "31",
                        "--city", self.sites[0].parent / "walls.gml", "--city-order", "yx",
                        "--city-crs", "EPSG:6697",
                        "--lidar", "tile.las", "--lidar-order", "xy", "--lidar-crs", "EPSG:32654",
                        "--out", "las.json"], cwd=self.root, check=True, capture_output=True)
        wall, scan = json.loads((self.root / "las.json").read_text())["objects"]
        self.assertEqual(wall["vertices"][0], [0,0,0])
        first, second = scan["vertices"]
        self.assertEqual(first, [0,0,1])
        self.assertAlmostEqual(second[0], 1, places=2)
        self.assertEqual(second[2], 13)


if __name__ == "__main__":
    unittest.main()
