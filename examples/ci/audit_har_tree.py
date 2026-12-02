"""Audit a reviewed HAR-only tree with the published Alpha 10 package."""
import argparse
from importlib.metadata import version
from pathlib import Path

from audit_tree import collect, emit_summary, summarize


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--github-summary", action="store_true")
    parser.add_argument("--junit", type=Path)
    args = parser.parse_args(argv)
    if version("iot-fixturekit") != "0.1.0a10":
        report = {"schema_version": 1, "profile": "generic", "status": "error",
                  "error": "unsupported-har-audit-version"}
        return emit_summary(report, 2, False, args.junit, [("error", ())])
    try:
        files = collect(args.root, ".har")
    except (OSError, ValueError):
        report = {"schema_version": 1, "profile": "generic", "status": "error",
                  "error": "invalid-or-empty-fixture-tree"}
        return emit_summary(report, 2, args.github_summary, args.junit, [("error", ())])
    outcomes = [] if args.junit is not None else None
    code, report = summarize(files, "generic", outcomes)
    return emit_summary(report, code, args.github_summary, args.junit, outcomes)


if __name__ == "__main__":
    raise SystemExit(main())
