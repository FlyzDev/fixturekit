"""Run selected bundled scenarios and save a local Studio dashboard."""
import argparse
import json
from pathlib import Path
import sys

from ..scenario.catalog import CATALOG, public_catalog
from ..scenario.run_lab import execute
from .render_report import render_many, validate

EXIT = {"pass": 0, "fail": 1, "error": 2}


def run_collection(scenarios, output_dir):
    if not scenarios or len(scenarios) > len(CATALOG):
        raise ValueError("invalid scenario selection")
    if len(set(scenarios)) != len(scenarios) or any(name not in CATALOG for name in scenarios):
        raise ValueError("unknown or repeated scenario")
    output = Path(output_dir)
    # Require a new directory, rather than overwrite previous evidence.
    output.mkdir(exist_ok=False)
    reports = []
    for name in scenarios:
        report = validate(execute(name))
        if report["scenario"] != name:
            raise ValueError("unexpected scenario report")
        with (output / (name + ".json")).open("x", encoding="utf-8") as handle:
            json.dump(report, handle, indent=2)
            handle.write("\n")
        reports.append(report)
    dashboard = render_many(reports)
    with (output / "dashboard.html").open("x", encoding="utf-8") as handle:
        handle.write(dashboard)
    status = max((report["status"] for report in reports), key=EXIT.__getitem__)
    return {"status": status, "reports": len(reports), "dashboard": "dashboard.html"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List bundled scenarios")
    parser.add_argument("--scenario", choices=CATALOG, action="append",
                        help="Select a scenario; default runs all bundled scenarios")
    parser.add_argument("--output-dir", type=Path, help="New directory for JSON and HTML reports")
    args = parser.parse_args(argv)
    if args.list:
        if args.scenario or args.output_dir:
            parser.error("--list cannot be combined with execution arguments")
        print(json.dumps(public_catalog(), indent=2))
        return 0
    if args.output_dir is None:
        parser.error("--output-dir is required for execution")
    try:
        result = run_collection(args.scenario or list(CATALOG), args.output_dir)
    except (OSError, ValueError, TypeError):
        print("Studio execution or report output failed. A partial output directory may remain.",
              file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return EXIT[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
