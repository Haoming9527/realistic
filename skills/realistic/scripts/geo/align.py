"""Align small, pre-cropped survey extracts to one east/north/up metre frame."""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET


class Site:
    def __init__(self, lon, lat, height):
        self.origin = (lon, lat, height)
        self.check(lon, lat, height)
        phi = math.radians(lat)
        self.s, self.c = math.sin(phi), math.cos(phi)
        self.n = self.radius(self.s)
        self.objects = []

    @staticmethod
    def check(lon, lat, height):
        if not (-180 <= lon <= 180 and -90 <= lat <= 90 and math.isfinite(height)):
            raise ValueError("expected longitude, latitude and finite height in metres")

    @staticmethod
    def radius(s):
        return 6378137 / math.sqrt(1 - 0.0066943799901413165 * s**2)

    def local(self, lon, lat, height):
        self.check(lon, lat, height)
        # Project the ellipsoid onto the local tangent plane. Preserve surveyed
        # vertical differences directly, without introducing curvature sag.
        dl = math.radians(lon - self.origin[0])
        phi = math.radians(lat)
        s, c = math.sin(phi), math.cos(phi)
        r = self.radius(s)
        x = r * c * math.sin(dl)
        dx = r * c * math.cos(dl) - self.n * self.c
        dz = (r * s - self.n * self.s) * (1 - 0.0066943799901413165)
        if math.hypot(x, dx, dz) > 5000:
            raise ValueError("more than 5 km from origin, clip the input or check CRS and axis order")
        return tuple(round(v, 5) for v in (x, self.c * dz - self.s * dx, height - self.origin[2]))

    def add(self, name, kind, vertices, faces=None):
        if not vertices:
            raise ValueError(f"empty geometry for {name}")
        self.objects.append(dict(name=name, kind=kind, vertices=vertices, faces=faces or []))

    def osm(self, path):
        root = ET.parse(path).getroot()
        nodes = {v.get("id"): (float(v.attrib["lon"]), float(v.attrib["lat"]))
                 for v in root.findall("node")}
        for way in root.findall("way"):
            tags = {t.get("k"): t.get("v") for t in way.findall("tag")}
            kind = next((k for k in ("building", "highway", "railway")
                         if tags.get(k) not in (None, "no")), None)
            if not kind:
                continue
            name = f"{kind}-{way.attrib['id']}"
            points = [self.local(*nodes[q.attrib["ref"]], self.origin[2])
                      for q in way.findall("nd")]
            if len(points) < 2:
                raise ValueError(f"missing geometry for {name}")
            if kind != "building":
                self.add(name, "line", points)
                continue
            if points[0] != points[-1]:
                raise ValueError(f"open footprint for {name}")
            points.pop()
            n = len(points)
            area = sum(p[0]*q[1]-p[1]*q[0] for p, q in zip(points, points[1:]+points[:1]))
            if len(set(points)) != n or abs(area) < 1e-6:
                raise ValueError(f"invalid footprint for {name}")
            if area < 0:
                points.reverse()
            if "height" not in tags:
                self.add(name, "line", points + [points[0]])
                continue
            try:
                height = float((tags["height"] or "").strip().removesuffix("m"))
            except ValueError as exc:
                raise ValueError(f"expected a metric height for {name}") from exc
            if not math.isfinite(height) or height <= 0:
                raise ValueError(f"invalid height for {name}")
            faces = [list(reversed(range(n))), list(range(n, n*2))]
            for i in range(n):
                j = (i+1) % n
                faces.append([i, j, n+j, n+i])
            self.add(name, "mesh", points + [(x,y,height) for x,y,_ in points], faces)

    def converter(self, crs, order):
        if not crs or order not in ("xy", "yx"):
            raise ValueError("supply source CRS and axis order explicitly")
        transform = None
        if crs.upper() != "EPSG:4326":
            from pyproj import Transformer
            transform = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)

        def convert(x, y, z):
            if order == "yx":
                x, y = y, x
            if transform:
                x, y = transform.transform(x, y, errcheck=True)
            return self.local(x, y, z)
        return convert

    def city(self, path, crs, order):
        convert = self.converter(crs, order)
        start = len(self.objects)
        for _, elem in ET.iterparse(path):
            if elem.tag.split("}")[-1] not in ("Polygon", "Triangle"):
                continue
            if elem.find("{*}interior") is not None:
                raise ValueError("pre-triangulate CityGML surfaces with holes")
            ring = elem.find("{*}exterior/{*}LinearRing")
            if ring is None:
                raise ValueError("expected an inline exterior LinearRing")
            coords = ring.findall("{*}posList") or ring.findall("{*}pos")
            vertices = []
            for txt in coords:
                values = list(map(float, (txt.text or "").split()))
                if txt.get("srsDimension", "3") != "3" or len(values) % 3:
                    raise ValueError("expected CityGML triples")
                vertices.extend(convert(*values[i:i+3]) for i in range(0, len(values), 3))
            if len(vertices) < 4 or vertices[0] != vertices[-1]:
                raise ValueError("expected a closed CityGML ring")
            vertices.pop()
            # Area in all three projections catches flat rings without losing
            # valid vertical walls. Reject repeated corners before tessellation.
            edges = list(zip(vertices, vertices[1:] + vertices[:1]))
            area = [sum(p[i]*q[j] - p[j]*q[i] for p, q in edges)
                    for i, j in ((0, 1), (1, 2), (2, 0))]
            if len(set(vertices)) != len(vertices) or math.hypot(*area) < 1e-6:
                raise ValueError("degenerate CityGML surface")
            label = next((v for k, v in elem.items() if k.split("}")[-1] == "id"), str(len(self.objects)))
            self.add(f"surface-{label}", "mesh", vertices, [list(range(len(vertices)))])
            elem.clear()
        if len(self.objects) == start:
            raise ValueError("no inline CityGML surfaces")

    def lidar(self, path, crs, order, stride):
        convert = self.converter(crs, order)
        points = []
        if path.suffix.lower() in (".las", ".laz"):
            import laspy
            with laspy.open(path) as src:
                offset = 0
                for block in src.chunk_iterator(50000):
                    keep = slice((-offset) % stride, None, stride)
                    points.extend(convert(*v) for v in zip(block.x[keep], block.y[keep], block.z[keep]))
                    offset += len(block)
        else:
            # CSV and XYZ exported by desktop tools can start with a UTF-8 BOM.
            with path.open(encoding="utf-8-sig") as stream:
                rows = (line.split("#")[0].strip() for line in stream)
                for i, row in enumerate(filter(None, rows)):
                    if i % stride == 0:
                        xyz = (row.split(",") if "," in row else row.split())[:3]
                        if len(xyz) != 3:
                            raise ValueError("expected XYZ triples")
                        points.append(convert(*map(float, xyz)))
        self.add("survey", "points", points)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--origin", type=float, nargs=3, metavar=("LON", "LAT", "Z"), required=True)
    cli.add_argument("--osm", type=Path)
    for source in ("city", "lidar"):
        cli.add_argument(f"--{source}", type=Path)
        cli.add_argument(f"--{source}-crs")
        cli.add_argument(f"--{source}-order", choices=("xy", "yx"))
    cli.add_argument("--stride", type=int, default=1)
    cli.add_argument("--out", type=Path, required=True)
    args = cli.parse_args()
    try:
        if args.stride < 1:
            raise ValueError("stride must be positive")
        site = Site(*args.origin)
        if args.osm:
            site.osm(args.osm)
        if args.city:
            site.city(args.city, args.city_crs, args.city_order)
        if args.lidar:
            site.lidar(args.lidar, args.lidar_crs, args.lidar_order, args.stride)
        if not site.objects:
            raise ValueError("no supported geometry")
        data = dict(origin=site.origin, units="ENU metres", objects=site.objects)
        with args.out.open("x", encoding="utf8") as stream:
            json.dump(data, stream, allow_nan=False, separators=(",", ":"))
        print(f"Wrote {len(site.objects)} objects to {args.out}")
    except (ValueError, KeyError, ET.ParseError, OSError, ImportError, RuntimeError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
