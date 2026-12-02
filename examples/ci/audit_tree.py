"""Audit a small reviewed fixture tree using the installed FixtureKit."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import stat

from iot_fixturekit.audit import audit_file, main as audit_main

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


def summarize(files, profile):
    """Count outcomes without retaining input contents or per-file findings."""
    counts = {"clean": 0, "with_findings": 0, "invalid": 0}
    rules = Counter()
    for path in files:
        try:
            findings = audit_file(path, profile)
        except (OSError, ValueError, TypeError, RecursionError):
            counts["invalid"] += 1
            continue
        if findings:
            counts["with_findings"] += 1
            # One contribution per rule per file, not per matching line.
            rules.update({finding.rule for finding in findings})
        else:
            counts["clean"] += 1
    code = 2 if counts["invalid"] else 1 if counts["with_findings"] else 0
    report = {"schema_version": 1, "profile": profile,
              "status": ("pass", "fail", "error")[code],
              "files": len(files), **counts,
              "files_by_rule": dict(sorted(rules.items()))}
    return code, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--profile", default="generic",
                        choices=("generic", "tuya", "kasa", "overkiz", "pyisyox", "plugwise"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list-only", action="store_true",
                        help="print local relative file paths instead of auditing; not for public CI logs")
    mode.add_argument("--summary", action="store_true",
                      help="emit a path-free aggregate JSON report instead of per-file rows")
    args = parser.parse_args(argv)
    try:
        files = collect(args.root, ".xml" if args.profile == "plugwise" else ".json")
    except (OSError, ValueError):
        if args.summary:
            print(json.dumps({"schema_version": 1, "profile": args.profile,
                              "status": "error", "error": "invalid-or-empty-fixture-tree"}, sort_keys=True))
        else:
            print('{"error":"invalid-or-empty-fixture-tree"}')
        return 2
    if args.summary:
        code, report = summarize(files, args.profile)
        print(json.dumps(report, sort_keys=True))
        return code
    if args.list_only:
        for index, path in enumerate(files, 1):
            print(json.dumps({"file_index": index,
                              "relative_path": path.relative_to(args.root).as_posix()}, ensure_ascii=True))
        return 0
    # A single call preserves globally ordered ordinals and exit-code precedence.
    # The separator prevents a filename beginning with "-" becoming an option.
    return audit_main(["--profile", args.profile, "--", *map(str, files)])


if __name__ == "__main__":
    raise SystemExit(main())
