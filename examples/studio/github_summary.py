"""Append a verified Studio collection summary to GitHub Actions Job Summary."""
import argparse
import os
from pathlib import Path
import sys

from .export_summary import export

UNAVAILABLE = (
    "## FixtureKit Studio summary\n\n"
    "No verified complete collection is available. Inspect the execution "
    "step and retained artifacts; missing checks are not passing checks.\n"
)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    destination = os.environ.get("GITHUB_STEP_SUMMARY")
    if not destination:
        print("GitHub Actions summary destination unavailable.", file=sys.stderr)
        return 2
    code = 0
    try:
        summary = export(args.directory)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        summary = UNAVAILABLE
        code = 2
    try:
        # GitHub supplies the destination. No path from a report is used.
        with Path(destination).open("a", encoding="utf-8", newline="\n") as f:
            f.write("\n" + summary + "\n")
    except OSError:
        print("Could not append GitHub Actions summary.", file=sys.stderr)
        return 2
    if code:
        print("Studio collection unavailable or invalid.", file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
