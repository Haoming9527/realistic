"""Keep repository code easy to navigate, even in a checkout without Git."""

import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


ROOT = Path(__file__).resolve().parents[1]
MAX_LINES = 500
SOURCE_TYPES = {
    ".py", ".js", ".cjs", ".mjs", ".jsx", ".ts", ".mts", ".tsx", ".css", ".html",
    ".gd", ".gdshader", ".glsl", ".wgsl", ".vert", ".frag", ".cpp", ".h", ".hpp",
    ".c", ".cs", ".rs", ".sh", ".ps1", ".yml", ".yaml",
}


def oversized_files(root):
    """Count physical lines including comments, blanks and unterminated final lines."""
    for folder, dirs, names in os.walk(root):
        here = Path(folder)
        dirs[:] = [d for d in dirs if d not in {"__pycache__", "node_modules", ".venv"}]
        if here == root:
            dirs[:] = [d for d in dirs if d not in {".git", ".work", "releases"}]
        if here.is_relative_to(root / "benchmarks") and "local" in dirs:
            dirs.remove("local")
        for name in names:
            path = here / name
            if path.suffix.lower() not in SOURCE_TYPES or path.is_symlink():
                continue
            with path.open(encoding="utf-8") as source:
                lines = sum(1 for _ in source)
            if lines > MAX_LINES:
                yield f"{path.relative_to(root).as_posix()} ({lines} lines)"


class SourceLayout(unittest.TestCase):
    def test_repository_line_limit(self):
        offenders = sorted(oversized_files(ROOT))
        self.assertFalse(offenders, "Split by responsibility\n" + "\n".join(offenders))

    def test_exact_limit_and_unterminated_last_line(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "nested").mkdir()
            (root / "nested/ok.py").write_bytes(b"#\n" * 500)
            (root / "nested/large.mjs").write_bytes(b"//\r\n" * 500 + b"//")
            (root / "node_modules").mkdir()
            (root / "node_modules/dependency.js").write_bytes(b"//\n" * 501)
            self.assertEqual(list(oversized_files(root)), ["nested/large.mjs (501 lines)"])
