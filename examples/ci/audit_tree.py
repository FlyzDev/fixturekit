"""Audit a small reviewed fixture tree using the installed FixtureKit."""
import argparse
import os
from pathlib import Path
import stat

from iot_fixturekit.audit import main as audit_main

MAX_FILES = 4096
MAX_ENTRIES = 20000


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def walk_error(error):
    raise error


def collect(root, suffix):
    root = Path(root)
    if linked(root) or not root.is_dir():
        raise ValueError("invalid reviewed fixture root")
    files = []
    entries = 0
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
        entries += len(dirs) + len(names)
        if entries > MAX_ENTRIES:
            raise ValueError("fixture tree entry limit")
        base = Path(directory)
        dirs[:] = sorted(name for name in dirs if not linked(base / name))
        for name in names:
            path = base / name
            if path.suffix.lower() != suffix:
                continue
            if linked(path) or not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError("nonregular fixture candidate")
            files.append(path)
            if len(files) > MAX_FILES:
                raise ValueError("fixture tree file limit")
    if not files:
        raise ValueError("empty fixture selection")
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--profile", default="generic",
                        choices=("generic", "tuya", "kasa", "overkiz", "pyisyox", "plugwise"))
    args = parser.parse_args(argv)
    try:
        files = collect(args.root, ".xml" if args.profile == "plugwise" else ".json")
    except (OSError, ValueError):
        print('{"error":"invalid-or-empty-fixture-tree"}')
        return 2
    # A single call preserves globally ordered ordinals and exit-code precedence.
    # The separator prevents a filename beginning with "-" becoming an option.
    return audit_main(["--profile", args.profile, "--", *map(str, files)])


if __name__ == "__main__":
    raise SystemExit(main())
