"""Export terrain depth from range.py without rendering or changing the scene.

blender -b out/mountains.blend -P showcase/mountains/depth.py -- out/depth.png [out/sun.png [out/wind.png [out/depth-4k.png]]]

Depth bytes are round(Y / 50 m), clamped to 1..255. Zero means sky.
The optional 3840 × 2920 map samples the same camera at twice the resolution.
Optional sun map texel (i, j) represents (-680 + 2i, 3100 + 5j) metres
from the top left. Direct sunlight clears the terrain at Z = 690 * red - 400
metres (linear red in [0, 1]). Approximate the 0.533 degree disk in the
shader with smoothstep(Z - w, Z + w, p.z) and w = 0.00465 * (5280 - p.y)
for the main ridge at Y ≈ 5280 m. The optional wind map has the same
footprint. Red gives terrain height and green gives clearance to the
broad western light, both using the solar height encoding. Blue is the
distance along the western ray to the blocking terrain, divided by 2000 m.
"""

import sys
import zlib
from pathlib import Path
from struct import pack

import numpy as np


def rasterize(buffer, points, triangles):
    """Test pixel centers in each triangle's bounding box in small batches."""
    h, w = buffer.shape
    a, b, c = points[triangles.T]
    lo = np.minimum(np.minimum(a[:, :2], b[:, :2]), c[:, :2])
    hi = np.maximum(np.maximum(a[:, :2], b[:, :2]), c[:, :2])
    left, top = np.maximum(np.ceil(lo), 0).astype(np.int32).T
    right, bottom = np.minimum(np.floor(hi), (w - 1, h - 1)).astype(np.int32).T
    width = np.maximum(0, right - left + 1)
    count = width * np.maximum(0, bottom - top + 1)
    index = np.repeat(np.arange(len(count)), count)
    if not len(index):
        return
    offset = np.arange(len(index)) - (count.cumsum() - count)[index]
    row, col = np.divmod(offset, width[index])
    x = col + left[index]
    y = row + top[index]

    # Screen-space barycentric weights interpolate reciprocal depth exactly.
    # Treat both windings as opaque, including the backs of overhanging rocks.
    ax, ay, az = a[index].T
    bx, by, bz = (b - a)[index].T
    cx, cy, cz = (c - a)[index].T
    dx, dy = x - ax, y - ay
    det = bx * cy - by * cx
    with np.errstate(divide="ignore", invalid="ignore"):
        u = (dx * cy - dy * cx) / det
        v = (bx * dy - by * dx) / det
        inside = (u >= 0) & (v >= 0) & (u + v <= 1)
    depth = az[inside] + u[inside] * bz[inside] + v[inside] * cz[inside]
    np.maximum.at(buffer, (y[inside], x[inside]), depth)


def surfaces(scene):
    for obj in scene.objects:
        if obj.type != "MESH" or obj.hide_render or obj.name == "Valley cloud":
            continue
        mesh = obj.data
        coords = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", coords.ravel())
        yield mesh, coords.astype(np.float64).T


def terrain(scene, scale=1):
    # The range.py camera is level at the origin, looking along world +Y.
    cx, cy, focal = 960 * scale, 956 * scale, 7160 * scale
    buffer = np.zeros((1460 * scale, 1920 * scale))
    batch = 32768 // (scale * scale)
    for mesh, (x, y, z) in surfaces(scene):
        # Project to integer pixel centers, with row 0 at the top.
        points = np.column_stack(
            (cx - 0.5 + focal * x / y, cy - 0.5 - focal * z / y, 1 / y)
        )
        mesh.calc_loop_triangles()
        triangles = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
        for start in range(0, len(triangles), batch):
            rasterize(buffer, points, triangles[start : start + batch])

    pixels = np.zeros(buffer.shape, dtype=np.uint8)
    ground = buffer > 0
    pixels[ground] = np.clip(np.rint(1 / buffer[ground] / 50), 1, 255)
    return pixels


def lightfield(scene, source):
    # Shear into coordinates constant along the ray to the Sun. Include
    # sideways travel across the valley and one neighbor for interpolation.
    sx, sy, sz = scene.objects[source].matrix_world.col[2][:3]
    x0, y0, dx, dy = -680, 3100, 2, 5
    xs = np.arange(x0, 681, dx)
    travel = np.arange(y0, 5001, dy)[:, None] - y0
    sample = xs - travel * sx / sy
    origin = np.floor(sample.min() / dx) * dx
    columns = (sample - origin) / dx
    western = source == "Western sky bounce"
    # Beyond this guard interval all penumbras are already at the largest
    # stored width. Heights still include terrain beyond the guard.
    rows = len(travel) + (int(np.ceil(2000 * sy / dy)) if western else 0)
    heights = np.full((rows, int(columns.max()) + 2), -400 - travel.max() * sz / sy)
    ground = np.full((len(travel), len(xs)), -400.0)

    def record(col, distance, level):
        row = np.floor(distance / dy).astype(np.int32)
        valid = (row >= 0) & (col >= 0) & (col < heights.shape[1])
        # All more distant ranges still cast into the final row.
        row = np.minimum(row[valid], heights.shape[0] - 1)
        np.maximum.at(heights, (row, col[valid]), level[valid])

    for mesh, (x, y, z) in surfaces(scene):
        if western:
            # First record peaks within each 2 × 5 m cell. Cover holes in
            # steep faces with the triangle crossing the cell centre.
            gx, gy = (x - x0) / dx, (y - y0) / dy
            j, i = np.rint(gx).astype(np.int32), np.rint(gy).astype(np.int32)
            valid = (j >= 0) & (j < len(xs)) & (i >= 0) & (i < len(travel))
            np.maximum.at(ground, (i[valid], j[valid]), z[valid])
            mesh.calc_loop_triangles()
            points = np.column_stack((gx, gy, z))
            triangles = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
            mesh.loop_triangles.foreach_get("vertices", triangles.ravel())
            for start in range(0, len(triangles), 32768):
                rasterize(ground, points, triangles[start : start + 32768])
        distance = y - y0
        across = (x - origin - distance * sx / sy) / dx
        level = z - distance * sz / sy
        col = np.rint(across).astype(np.int32)
        record(col, distance, level)

        # Span empty bins along long edges, particularly the western rim.
        edges = np.empty((len(mesh.edges), 2), dtype=np.int32)
        mesh.edges.foreach_get("vertices", edges.ravel())
        a, b = edges.T
        gaps = np.abs(col[a] - col[b]) > 1
        a, b = a[gaps], b[gaps]
        count = np.abs(col[a] - col[b]) - 1
        index = np.repeat(np.arange(len(count)), count)
        offset = np.arange(len(index)) - (count.cumsum() - count)[index]
        i, j = a[index], b[index]
        c = np.minimum(col[i], col[j]) + 1 + offset
        t = (c - across[i]) / (across[j] - across[i])
        record(
            c,
            distance[i] + t * (distance[j] - distance[i]),
            level[i] + t * (level[j] - level[i]),
        )

    if western:
        before = heights.copy()
    np.maximum.accumulate(heights[::-1], axis=0, out=heights[::-1])
    if western:
        # Distance to the closest surface that touches the light ray
        # clearing all the terrain behind it, for a finite area source.
        row = np.arange(rows)[:, None]
        hit = np.where(before == heights, row, rows)
        blocker = np.minimum.accumulate(hit[::-1], axis=0)[::-1]
        metres = ((blocker - row) * dy / sy)[: len(travel)]
    heights = heights[: len(travel)]
    # Return to world X and Z, sampling at the exact center of each texel.
    left = np.floor(columns).astype(np.int32)
    a = np.take_along_axis(heights, left, axis=1)
    b = np.take_along_axis(heights, left + 1, axis=1)
    level = a + (columns - left) * (b - a) + travel * sz / sy

    def encode(values):
        return np.clip(np.rint((values + 400) * 255 / 690), 0, 255).astype(np.uint8)

    if not western:
        return encode(level)
    nearest = np.take_along_axis(metres, np.rint(columns).astype(np.int32), axis=1)
    length = np.clip(np.rint(nearest * 255 / 2000), 0, 255).astype(np.uint8)
    return np.dstack((encode(ground), encode(level), length))


def sunlight(scene):
    return lightfield(scene, "Sun")


def wind(scene):
    return lightfield(scene, "Western sky bounce")


def write_png(path, pixels):
    """Write 8-bit linear grayscale or RGB without Blender's color transform."""

    def chunk(tag, data):
        return pack(">I", len(data)) + tag + data + pack(">I", zlib.crc32(tag + data))

    h, w = pixels.shape[:2]
    mode = 2 if pixels.ndim == 3 else 0
    pixels = pixels.reshape(h, -1)
    header = pack(">IIBBBBB", w, h, 8, mode, 0, 0, 0)
    rows = np.pad(pixels, ((0, 0), (1, 0)))  # Filter type 0 for each scanline.
    path.write_bytes(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", header)
        + chunk(b"IDAT", zlib.compress(rows, 9))
        + chunk(b"IEND", b"")
    )


if __name__ == "__main__":
    import bpy

    paths = sys.argv[sys.argv.index("--") + 1 :]
    output = Path(paths[0])
    write_png(output, terrain(bpy.context.scene))
    print(f"Saved {output} (50 m per level, 0 for sky)")
    if len(paths) > 1:
        write_png(Path(paths[1]), sunlight(bpy.context.scene))
        print(f"Saved {paths[1]} (direct solar clearance, -400 to 290 m)")
    if len(paths) > 2:
        write_png(Path(paths[2]), wind(bpy.context.scene))
        print(f"Saved {paths[2]} (ground, western sky clearance and blocker distance)")
    if len(paths) > 3:
        write_png(Path(paths[3]), terrain(bpy.context.scene, scale=2))
        print(f"Saved {paths[3]} (3840 × 2920, 50 m per level, 0 for sky)")
