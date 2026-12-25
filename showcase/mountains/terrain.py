"""Assemble swissALTI3D 2019 and SWISSIMAGE 2018 grids and rock samples. Source ©swisstopo."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
from http.client import IncompleteRead
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image
from PIL.TiffImagePlugin import ImageFileDirectory_v2

BASE = "https://data.geo.admin.ch/ch.swisstopo"
# LV95 kilometre squares, ordered west to east and north to south.
EAST = range(2638, 2645)
NORTH = range(1159, 1155, -1)
SIZE = 500
SOURCES = {
    "terrain": ("swissalti3d", 2019, "2_2056_5728"),
    "ortho": ("swissimage-dop10", 2018, "2_2056"),
}
# LV95 square and northwest corner in 256-pixel blocks on the 10 cm grid.
DETAIL = {"rock": ("2642-1157", 5, 0), "talus": ("2641-1158", 29, 20)}
SHA256 = {
    "terrain": "137a8e81b7610635bb91573535769efa182df59ec2f94cb84221993eeef96511",
    "ortho": "0e5c866c971a47f3de1e8d93f9bbf185f4da9f648f23d020fd42866c46c021a8",
    "rock": "43d1ac61191da31555eb7c85189d3d29ffef8c5fb7a3015cb60e9adfd8fbf6b9",
    "talus": "ee445b1600839f64b8aaea99afe07aec8e3440694c8c00d56cbc2acade8dce99",
}


def fetch(url, start=0, stop=None):
    request = Request(url)
    if stop is not None:
        request.add_header("Range", f"bytes={start}-{stop - 1}")
    for attempt in range(3):
        try:
            with urlopen(request, timeout=30) as response:
                if stop is not None:
                    span = response.headers.get("Content-Range", "")
                    if response.status != 206 or not span.startswith(f"bytes {start}-{stop - 1}/"):
                        raise ValueError(f"Unexpected range response from {url}")
                data = response.read()
                if stop is not None and len(data) != stop - start:
                    raise OSError(f"Incomplete range from {url}")
                return data
        except (OSError, IncompleteRead) as error:
            if attempt == 2:
                raise RuntimeError(f"Failed to fetch {url}") from error
            sleep(2**attempt)


def download(name, path):
    collection, year, suffix = SOURCES[name]
    tile = f"{collection}_{year}_{path.stem}"
    path.write_bytes(fetch(f"{BASE}.{collection}/{tile}/{tile}_{suffix}.tif"))


def detail(name):
    """Read only the eight rows of JPEG blocks covering a 204.8 m square."""
    square, x, y = DETAIL[name]
    tile = f"swissimage-dop10_2018_{square}"
    url = f"{BASE}.swissimage-dop10/{tile}/{tile}_0.1_2056.tif"
    header = BytesIO(fetch(url, 0, 32768))
    tags = ImageFileDirectory_v2(header.read(8))
    header.seek(tags.next)
    tags.load(header)
    # TIFF width, height, block dimensions, JPEG compression and YCbCr color space.
    layout = tuple(tags.get(key) for key in (256, 257, 322, 323, 259, 262))
    if layout != (10000, 10000, 256, 256, 7, 6) or tags.get(33550, ())[:2] != (0.1, 0.1):
        raise ValueError(f"Unexpected SWISSIMAGE layout at {url}")
    offsets, sizes, tables = tags[324], tags[325], tags[347]
    grid = np.empty((2048, 2048, 3), dtype=np.uint8)
    for row in range(8):
        first = (y + row) * 40 + x
        strip = fetch(url, offsets[first], offsets[first + 7] + sizes[first + 7])
        for col in range(8):
            index = first + col
            start = offsets[index] - offsets[first]
            # Join the shared JPEG tables and block, omitting the intervening EOI/SOI.
            jpeg = tables[:-2] + strip[start + 2 : start + sizes[index]]
            with Image.open(BytesIO(jpeg)) as image:
                if image.size != (256, 256) or image.mode != "RGB":
                    raise ValueError(f"Unexpected JPEG block {index} at {url}")
                grid[row * 256 : (row + 1) * 256, col * 256 : (col + 1) * 256] = image
    if sha256(grid).hexdigest() != SHA256[name]:
        raise ValueError(f"Unexpected survey data for {name}.npy")
    return grid


def assemble(directory, name):
    if name == "terrain":
        grid = np.empty((2000, 3500), dtype="<f4")
        mode = "F"
    else:
        grid = np.empty((2000, 3500, 3), dtype=np.uint8)
        mode = "RGB"
    for row, north in enumerate(NORTH):
        for col, east in enumerate(EAST):
            path = directory / f"{east}-{north}.tif"
            with Image.open(path) as image:
                if image.size != (SIZE, SIZE) or image.mode != mode:
                    raise ValueError(f"Expected a {SIZE} × {SIZE} {mode} tile at {path}")
                y, x = row * SIZE, col * SIZE
                grid[y : y + SIZE, x : x + SIZE] = np.asarray(image)
    if sha256(grid).hexdigest() != SHA256[name]:
        raise ValueError(f"Unexpected survey data for {name}.npy")
    return grid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    output = parser.parse_args().output_dir
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as temp:
        directory = Path(temp)
        tiles = [directory / f"{x}-{y}.tif" for y in NORTH for x in EAST]
        with ThreadPoolExecutor(max_workers=5) as pool:
            for name in SOURCES:
                list(pool.map(partial(download, name), tiles))
                np.save(directory / f"{name}.npy", assemble(directory, name))
        (directory / "detail").mkdir()
        for name in DETAIL:
            np.save(directory / "detail" / f"{name}.npy", detail(name))
        (output / "detail").mkdir(exist_ok=True)
        for target in directory.rglob("*.npy"):
            target.replace(output / target.relative_to(directory))
    print(f"Saved terrain.npy, ortho.npy and detail samples in {output}. Source ©swisstopo")


if __name__ == "__main__":
    main()
