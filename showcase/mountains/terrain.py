"""Assemble aligned swissALTI3D 2019 and SWISSIMAGE 2018 grids at 2 m. Source ©swisstopo."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from hashlib import sha256
from http.client import IncompleteRead
from pathlib import Path
from tempfile import TemporaryDirectory
from time import sleep
from urllib.request import urlopen

import numpy as np
from PIL import Image

BASE = "https://data.geo.admin.ch/ch.swisstopo"
# LV95 kilometre squares, ordered west to east and north to south.
EAST = range(2638, 2645)
NORTH = range(1159, 1155, -1)
SIZE = 500
SOURCES = {
    "terrain": ("swissalti3d", 2019, "2_2056_5728"),
    "ortho": ("swissimage-dop10", 2018, "2_2056"),
}
SHA256 = {
    "terrain": "137a8e81b7610635bb91573535769efa182df59ec2f94cb84221993eeef96511",
    "ortho": "0e5c866c971a47f3de1e8d93f9bbf185f4da9f648f23d020fd42866c46c021a8",
}


def download(name, path):
    collection, year, suffix = SOURCES[name]
    tile = f"{collection}_{year}_{path.stem}"
    url = f"{BASE}.{collection}/{tile}/{tile}_{suffix}.tif"
    for attempt in range(3):
        try:
            with urlopen(url, timeout=30) as response:
                data = response.read()
            break
        except (OSError, IncompleteRead) as error:
            if attempt == 2:
                raise RuntimeError(f"Failed to fetch {url}") from error
            sleep(2**attempt)
    path.write_bytes(data)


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
        for name in SOURCES:
            target = directory / f"{name}.npy"
            target.replace(output / target.name)
    print(f"Saved terrain.npy and ortho.npy in {output}. Source ©swisstopo")


if __name__ == "__main__":
    main()
