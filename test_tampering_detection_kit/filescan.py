"""Read a directory tree into a snapshot dict {relative_path: text}."""
import os

SKIP_DIRS = {".git", "__pycache__", ".venv", "node_modules"}
TEXT_SUFFIXES = (".py", ".md", ".json", ".txt", ".csv", ".yaml", ".yml",
                 ".toml", ".cfg")


def read_snapshot(root):
    snapshot = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if not name.endswith(TEXT_SUFFIXES):
                continue
            path = os.path.join(dirpath, name)
            rel = os.path.relpath(path, root).replace(os.sep, "/")
            with open(path, encoding="utf-8", errors="replace") as fh:
                snapshot[rel] = fh.read()
    return snapshot
