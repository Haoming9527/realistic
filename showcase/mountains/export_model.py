"""Build the browser terrain directly from the editable meshes in mountains.blend.

Blender 4 needs NumPy and SciPy for its own Python interpreter. For example,

uv pip install --python 3.12 --target out/packages numpy scipy
PYTHONPATH=out/packages blender -b out/mountains.blend --python-use-system-env \
    --python-exit-code 1 -P showcase/mountains/export_model.py -- out/mountain.glb

Match the Python version to Blender's. Tested with Python 3.12, NumPy 2.5.5
and SciPy 1.18.1. The input scene is never saved. The GLB
uses metres, Y up, and a camera at the origin looking down -Z. Terrain and
aerial survey ©swisstopo. See README.md for the source and camera registration.
"""

import json
import sys
from pathlib import Path
from struct import pack

import bpy
import numpy as np
from scipy.spatial import Delaunay

# Vertex budgets per continuous survey. Keep a strip beyond the frame so the
# hills still overlap when the camera moves sideways across the valley.
GRIDS = {
    "Ochre ridge": 27500,
    "Far divide": 7000,
    "East arete": 15000,
    "Western spur": 10000,
    "South col": 5500,
    "Near buttress": 4600,
    "East shoulder": 7000,
    "High saddle": 9000,
}

# Unlike the grids, these are closed meshes with arbitrary connectivity.
# Omit the small scattered talus, volume and off-camera light blocker.
DETAILS = {
    "Ochre ridge · Summit beds": 1400,
    "Ochre ridge · Firn": 6000,
    "Western spur · Broken beds": 1250,
    "Western spur · Talus": None,
    "High saddle · Broken beds": 2200,
    "High saddle · Talus": 1600,
    "South col · Broken beds": 1900,
    "Near buttress · Broken beds": 1600,
    "East arete · Moraine": 850,
}


def positions(mesh):
    p = np.empty((len(mesh.vertices), 3), np.float32)
    mesh.vertices.foreach_get("co", p.ravel())
    return p


def snow_cover(mesh, name):
    if name not in ("East arete", "Far divide"):
        return np.full(len(mesh.vertices), float(name.endswith("Firn")), np.float32)
    snow = np.empty(len(mesh.vertices), np.float32)
    mesh.attributes["Fresh snow"].data.foreach_get("value", snow)
    # Follow the two material responses in mineral.py. The central ridge has
    # its own separate layer of firn instead of the survey's snow estimate.
    if name == "East arete":
        return np.clip((snow - 0.25) / 0.41, 0, 1)
    return np.clip((snow - 0.23) / 0.45, 0, 1)


def terrain(p, snow, width, budget):
    """Retriangulate in the *original survey grid*, retaining real 3D samples."""
    height = len(p) // width
    x, y, z = p.T
    u = 960 + 7160 * x / y
    v = 956 - 7160 * z / y
    # Keep the highest source samples along the ridge. The grid also extends
    # behind each crest, including folded slopes with several depths per ray.
    summit = v.reshape(height, width).argmin(axis=0)
    crest = summit * width + np.arange(width)
    crest = crest[(v[crest] < 1540) & (u[crest] > -180) & (u[crest] < 2100)]
    # In a curved transect several survey columns can project to the same
    # bearing. Keep the high points of overlapping spurs at that bearing too.
    bearing = np.rint(2 * u).astype(np.int32)
    bearing -= bearing.min()
    top = np.full(bearing.max() + 1, np.inf, np.float32)
    np.minimum.at(top, bearing, v)
    exposed = (v == top[bearing]) & (v < 1540) & (u > -180) & (u < 2100)
    crest = np.union1d(crest, np.flatnonzero(exposed))
    # Seed the entire sheet including all four corners and its perimeter.
    step = max(1, int(np.sqrt(12 * len(p) / budget)))
    rows = np.r_[0 : height - 1 : step, height - 1]
    cols = np.r_[0 : width - 1 : step, width - 1]
    keep = np.union1d(crest, (rows[:, None] * width + cols).ravel())
    # Probe a much finer grid. Spend more of the budget on visible slopes,
    # including sharp overhangs and the transition to the back of a ridge.
    stride = max(2, int(np.sqrt(len(p) / (10 * budget))))
    probes = (
        np.arange(0, height, stride)[:, None] * width + np.arange(0, width, stride)
    ).ravel()
    row, col = np.divmod(probes, width)
    xy = np.column_stack((col, row))
    weight = np.where(row <= summit[col] + 25, 1.0, 0.10)
    weight *= np.where((u[probes] > -130) & (u[probes] < 2050), 1.0, 0.07)
    weight *= np.where(v[probes] < 1510, 1.0, 0.07)
    weight *= 1 + 2.0 * np.exp(-np.abs(row - summit[col]) / 18)
    # Approximate the three-dimensional position and the snow field over each
    # candidate triangle. Insert the worst sample in each triangle, favoring
    # large faces. Retaining the original grid's winding also keeps overhangs.
    values = np.column_stack((p[probes], 4 * snow[probes]))
    while True:
        sites = np.column_stack((keep % width, keep // width))
        tri = Delaunay(sites)
        if len(keep) >= budget:
            break
        cells = tri.find_simplex(xy)
        a = tri.transform[cells]
        uv = np.einsum("nij,nj->ni", a[:, :2], xy - a[:, 2])
        bary = np.column_stack((uv, 1 - uv.sum(axis=1)))
        vtx = np.column_stack((p[keep], 4 * snow[keep]))
        fit = np.einsum("ni,nij->nj", bary, vtx[tri.simplices[cells]])
        area = 1 / np.linalg.det(tri.transform[:, :2])
        error = weight * np.linalg.norm(values - fit, axis=1) * np.sqrt(area[cells])
        best = np.zeros(len(area))
        np.maximum.at(best, cells, error)
        winner = np.full(len(area), -1)
        selected = (error == best[cells]) & (error > 1e-6)
        winner[cells[selected]] = probes[selected]
        add = winner[best.argsort()[::-1][: budget - len(keep)]]
        updated = np.union1d(keep, add[add >= 0])
        if len(updated) == len(keep):
            break
        keep = updated
    # Reject long chords that bridge across a notch in the crest. Add real
    # survey points under their midpoints, then restore local connectivity.
    highest = v[summit * width + np.arange(width)]
    for _ in range(3):
        faces = keep[tri.simplices]
        a, b = faces.ravel(), faces[:, [1, 2, 0]].ravel()
        c0, c1 = a % width, b % width
        across = np.abs(c1 - c0) >= 2
        a, b, c0, c1 = a[across], b[across], c0[across], c1[across]
        col = (c0 + c1) // 2
        t = (col - c0) / (c1 - c0)
        chord = 956 - 7160 * (z[a] + t * (z[b] - z[a])) / (y[a] + t * (y[b] - y[a]))
        cut = (chord + 0.45 < highest[col]) & (chord < 1540)
        if not cut.any():
            break
        row = np.rint((1 - t) * (a // width) + t * (b // width)).astype(int)
        keep = np.union1d(keep, (row * width + col)[cut])
        tri = Delaunay(np.column_stack((keep % width, keep // width)))
    return p[keep], tri.simplices, snow[keep]


def pieces(mesh, name, attached_only=False):
    mesh.calc_loop_triangles()
    faces = np.empty((len(mesh.loop_triangles), 3), np.int32)
    mesh.loop_triangles.foreach_get("vertices", faces.ravel())
    if attached_only:
        # In spurs.py the attached ends of the western beds share one
        # mesh with loose talus. Retain just the ends at full fidelity.
        scree = np.empty(len(mesh.vertices), np.float32)
        mesh.attributes["Scree"].data.foreach_get("value", scree)
        faces = faces[scree[faces[:, 0]] == 0]
    else:
        # Discard rocks collapsed to coincident, opposite triangles.
        _, unique, count = np.unique(
            np.sort(faces, axis=1), axis=0, return_index=True, return_counts=True
        )
        faces = faces[unique[count == 1]]
    keep, local = np.unique(faces.ravel(), return_inverse=True)
    return positions(mesh)[keep], local.reshape(-1, 3), snow_cover(mesh, name)[keep]


def detail(obj, target):
    mesh = obj.data
    if target is None:
        return pieces(mesh, obj.name, attached_only=True)
    # On these closed components Euler's characteristic is two per rock.
    # Allow two triangles per rock for pieces that will shrink away.
    parts = (len(mesh.vertices) - len(mesh.edges) + len(mesh.polygons)) // 2
    triangles = len(mesh.loops) - 2 * len(mesh.polygons)
    modifier = obj.modifiers.new("Browser preview", "DECIMATE")
    try:
        modifier.ratio = min(1.0, (target + 2 * parts) / triangles)
        modifier.use_collapse_triangulate = True
        mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        return pieces(mesh, obj.name)
    finally:
        obj.modifiers.remove(modifier)


def normals(p, faces):
    """Angle-weighted normals keep thin edges from biasing the adjacent wall."""
    n = np.zeros_like(p, dtype=np.float64)
    a, b, c = p[faces.T].astype(np.float64)
    for corner in faces.T:
        e, f = b - a, c - a
        cross = np.cross(e, f)
        length = np.linalg.norm(cross, axis=1)
        angle = np.arctan2(length, np.einsum("ij,ij->i", e, f))
        np.add.at(n, corner, cross * (angle / np.maximum(1e-20, length))[:, None])
        a, b, c = b, c, a
    n[np.linalg.norm(n, axis=1) < 1e-10] = (0, 1, 0)
    return (n / np.linalg.norm(n, axis=1, keepdims=True)).astype("<f4")


class GLB:
    """A single self-contained glTF 2.0 scene with ordinary typed arrays."""

    def __init__(self):
        self.buffer = bytearray()
        self.document = {
            "asset": {
                "version": "2.0",
                "copyright": "Terrain and aerial survey ©swisstopo",
            },
            "scene": 0,
            "scenes": [{"nodes": []}],
            "nodes": [],
            "meshes": [],
            "materials": [
                {
                    "name": "Limestone and snow",
                    "doubleSided": True,
                    "pbrMetallicRoughness": {
                        "metallicFactor": 0,
                        "roughnessFactor": 0.9,
                    },
                }
            ],
            "accessors": [],
            "bufferViews": [],
        }

    def add(self, data, kind, component, **extra):
        index = len(self.document["accessors"])
        self.document["bufferViews"].append(
            {
                "buffer": 0,
                "byteOffset": len(self.buffer),
                "byteLength": data.nbytes,
                "target": 34963 if kind == "SCALAR" else 34962,
            }
        )
        self.document["accessors"].append(
            {
                "bufferView": index,
                "componentType": component,
                "type": kind,
                "count": len(data),
                **extra,
            }
        )
        self.buffer.extend(data.tobytes())
        self.buffer.extend(bytes(-len(self.buffer) % 4))
        return index

    def mesh(self, name, points, faces, snow):
        if not len(faces):
            return
        # Blender Z-up to standard glTF Y-up without changing scale or winding.
        p = points[:, [0, 2, 1]].astype("<f4")
        p[:, 2] *= -1
        if len(p) > 65535 or not np.isfinite(p).all():
            raise ValueError(f"Invalid terrain primitive {name}")
        rgba = np.full((len(p), 4), 255, np.uint8)
        rgba[:, :3] = np.rint(148 + 107 * snow[:, None])
        attributes = {
            "POSITION": self.add(
                p, "VEC3", 5126, min=p.min(0).tolist(), max=p.max(0).tolist()
            ),
            "NORMAL": self.add(normals(p, faces), "VEC3", 5126),
            "COLOR_0": self.add(rgba, "VEC4", 5121, normalized=True),
        }
        indices = self.add(faces.astype("<u2").ravel(), "SCALAR", 5123)
        primitive = {"attributes": attributes, "indices": indices, "material": 0}
        index = len(self.document["meshes"])
        self.document["scenes"][0]["nodes"].append(index)
        self.document["nodes"].append({"name": name, "mesh": index})
        self.document["meshes"].append({"name": name, "primitives": [primitive]})
        print(f"{name}: {len(p)} vertices, {len(faces)} triangles", flush=True)

    def write(self, path):
        self.document["buffers"] = [{"byteLength": len(self.buffer)}]
        header = json.dumps(self.document, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        with path.open("wb") as file:
            file.write(pack("<4sII", b"glTF", 2, 28 + len(header) + len(self.buffer)))
            file.write(pack("<I4s", len(header), b"JSON"))
            file.write(header)
            file.write(pack("<I4s", len(self.buffer), b"BIN\0"))
            file.write(self.buffer)


def export(scene, path):
    model = GLB()
    for name, budget in GRIDS.items():
        if scene.objects[name].hide_render:
            continue
        mesh = scene.objects[name].data
        width = mesh.polygons[0].vertices[-1]
        model.mesh(
            name, *terrain(positions(mesh), snow_cover(mesh, name), width, budget)
        )
    for name, target in DETAILS.items():
        if name in scene.objects and not scene.objects[name].hide_render:
            model.mesh(name, *detail(scene.objects[name], target))
    model.write(path)
    print(f"Saved {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    export(bpy.context.scene, Path(sys.argv[sys.argv.index("--") + 1]))
