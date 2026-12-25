"""Record a local project in recipe.json or verify its declared files offline.

Steps are text for a person to follow. Verification checks bytes against a
trusted recipe. It cannot establish completeness or guarantee identical renders.
"""

import argparse
import hashlib
import json
import ntpath
import re
import stat
import sys
from pathlib import Path, PureWindowsPath

SCHEMA = "realistic-recipe-v1"
MANIFEST = "recipe.json"
ROLES = ("source", "project", "image", "artifact")


def is_text(value):
    # Encoding also catches unpaired surrogates in escaped JSON strings.
    return isinstance(value, str) and bool(value.strip().encode("utf-8"))


def redirected(path):
    try:
        info = path.lstat()
    except FileNotFoundError:
        return False
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def reserved(part):
    # Validate on the producing host, even when it permits Windows device names.
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(part)
    return PureWindowsPath(part).is_reserved()


def local_file(bundle, name):
    if not is_text(name) or re.search(r'[\x00-\x1f<>:"\\|?*]', name):
        raise ValueError("Use relative filenames with forward slashes")
    path = bundle
    for part in name.split("/"):
        # Excludes '.', '..', empty components and Windows trailing dots/spaces.
        if not part or part.endswith((".", " ")) or reserved(part):
            raise ValueError(f"Invalid relative path: {name!r}")
        path /= part
        if redirected(path):
            raise ValueError(f"Linked entry in path: {name!r}")
    if not path.is_file():
        raise ValueError(f"Missing or non-regular file: {name!r}")
    return path


def inventory(bundle, entries):
    """Read only the prompt and explicitly named files, in declaration order."""
    seen = {MANIFEST}
    files = []
    for index, (role, name) in enumerate(entries):
        if role not in (ROLES if index else ("prompt",)):
            raise ValueError("Expected the prompt followed by declared project files")
        path = local_file(bundle, name)
        if name.casefold() in seen:
            raise ValueError(f"Duplicate or reserved path: {name!r}")
        seen.add(name.casefold())
        digest = hashlib.sha256()
        size = 0
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(block)
                size += len(block)
        files.append(
            {"role": role, "path": name, "size": size, "sha256": digest.hexdigest()}
        )
    return files


def validate(data):
    fields = {"prompt", "model", "effort", "revision"}
    lists = {"tools", "seeds", "steps"}
    if not isinstance(data, dict) or data.get("schema") != SCHEMA:
        raise ValueError("Unknown recipe schema")
    if "notes" in data:
        fields.add("notes")
    if data.keys() != fields | lists | {"schema", "files"}:
        raise ValueError("Missing or unexpected recipe field")
    for key in fields:
        if not is_text(data[key]):
            raise ValueError(f"Supply nonempty {key} text")
    for key in lists:
        values = data[key]
        if not isinstance(values, list) or not values or not all(map(is_text, values)):
            raise ValueError(f"Expected a nonempty list of {key}")
    files = data["files"]
    if not isinstance(files, list) or len(files) < 2:
        raise ValueError("Expected a prompt and at least one declared file")
    for row in files:
        if (
            not isinstance(row, dict)
            or row.keys() != {"role", "path", "size", "sha256"}
            or type(row["size"]) is not int
            or row["size"] < 0
            or not is_text(row["sha256"])
            or not re.fullmatch("[0-9a-f]{64}", row["sha256"])
        ):
            raise ValueError("Invalid file record")
    if hashlib.sha256(data["prompt"].encode()).hexdigest() != files[0]["sha256"]:
        raise ValueError("Embedded prompt differs from its recorded file")


def create(args):
    target = args.bundle / MANIFEST
    if redirected(target) or target.exists():
        raise ValueError(f"{MANIFEST} already exists")
    prompt = local_file(args.bundle, args.prompt).read_bytes().decode("utf-8")
    files = inventory(args.bundle, [("prompt", args.prompt), *args.file])
    data = {
        "schema": SCHEMA,
        "prompt": prompt,
        "tools": args.tool,
        "model": args.model,
        "effort": args.effort,
        "revision": args.revision,
        "seeds": args.seed,
        "steps": args.step,
        "files": files,
    }
    if args.notes is not None:
        data["notes"] = args.notes
    validate(data)
    encoded = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()
    with target.open("xb") as stream:
        stream.write(encoded)
    return len(files)


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate JSON key")
    return obj


def verify(bundle):
    raw = local_file(bundle, MANIFEST).read_text(encoding="utf-8")
    data = json.loads(raw, object_pairs_hook=unique)
    validate(data)
    expected = data["files"]
    actual = inventory(bundle, ((r["role"], r["path"]) for r in expected))
    changed = [r["path"] for r, a in zip(expected, actual) if r != a]
    if changed:
        raise ValueError("Size or SHA-256 mismatch: " + ", ".join(changed))
    return len(actual)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    add = sub.add_parser("create", help="Write a new recipe.json in an existing bundle")
    check = sub.add_parser("verify", help="Check the prompt and every listed file")
    for command in (add, check):
        command.add_argument("bundle", type=Path, help="Local project directory")
    add.add_argument("--prompt", required=True, help="Bundle-relative UTF-8 text file")
    add.add_argument(
        "--tool", action="append", required=True, help="Tool and version, repeatable"
    )
    add.add_argument("--model", required=True)
    add.add_argument("--effort", required=True)
    add.add_argument("--revision", required=True, help="Skill version or commit")
    add.add_argument(
        "--seed",
        action="append",
        required=True,
        help="e.g. scene=42 or unknown, repeatable",
    )
    add.add_argument(
        "--step",
        action="append",
        required=True,
        help="Replay instruction, repeat in order",
    )
    add.add_argument(
        "--file",
        nargs=2,
        action="append",
        required=True,
        metavar=("ROLE", "PATH"),
        help="Repeat for each bundle-relative source, project, image or artifact",
    )
    add.add_argument("--notes", help="Settings, environment or replay limitations")
    args = cli.parse_args()
    try:
        if redirected(args.bundle) or not args.bundle.is_dir():
            raise ValueError("Choose a local directory without a symlink or junction")
        if args.action == "create":
            print(json.dumps({"created": create(args)}))
        else:
            print(json.dumps({"verified": verify(args.bundle)}))
    except (OSError, ValueError, RecursionError) as error:
        print(f"Cannot {args.action} recipe: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
