"""Small, local, single-writer cache for render stages. Standard Python 3.9+."""

import hashlib
import json
import os
import tempfile
from pathlib import Path


def digest(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as file:
        for part in iter(lambda: file.read(2**20), b""):
            h.update(part)
    return h.hexdigest()


def identity(settings, inputs):
    """Pass a JSON-compatible value and a mapping from logical names to files."""
    data = {
        "schema": 1,
        "settings": settings,
        "inputs": {k: digest(p) for k, p in inputs.items()},
    }
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _receipt(path):
    return path.with_name(path.name + ".receipt.json")


def ready(path, key):
    """Accept only nonempty, byte-identical output for the requested inputs."""
    path = Path(path)
    try:
        row = json.loads(_receipt(path).read_text(encoding="utf-8"))
        return (
            isinstance(row, dict)
            and row.get("schema") == 1
            and row.get("key") == key
            and path.stat().st_size == row.get("size", 0) > 0
            and row.get("sha256") == digest(path)
        )
    except (ValueError, OSError, TypeError):
        return False


def produce(path, key, write, validate):
    """Render to a temporary sibling. Revalidate cached files. Return True on work."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    if ready(path, key) and validate(path):
        return False
    with tempfile.TemporaryDirectory(dir=path.parent, prefix=".work-") as folder:
        temp = Path(folder) / path.name
        write(temp)
        if (
            not temp.is_file()
            or temp.is_symlink()
            or not temp.stat().st_size
            or not validate(temp)
        ):
            raise ValueError(f"Invalid output for {path.name}")
        receipt = _receipt(temp)
        receipt.write_text(
            json.dumps(
                {
                    "schema": 1,
                    "key": key,
                    "size": temp.stat().st_size,
                    "sha256": digest(temp),
                },
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        os.replace(temp, path)
        os.replace(receipt, _receipt(path))
    return True
