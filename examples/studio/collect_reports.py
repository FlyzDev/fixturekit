"""Collect completed reports from separate test environments without rerunning them."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

from .render_report import read_report, render_many, report_counts

SCOPES = {
    "climate": ("climate-recovery", "climate-frozen"),
    "consumers": ("cosa", "kasa-energy"),
    "network": ("network-chaos",),
    "kasa-network": ("kasa-network",),
    "ha-network": ("ha-network",),
    "all": ("climate-recovery", "climate-frozen", "cosa", "kasa-energy"),
}
SCOPES["extended"] = SCOPES["all"] + SCOPES["network"] + SCOPES["kasa-network"] + SCOPES["ha-network"]
EXIT = {"pass": 0, "fail": 1, "error": 2}
DEMO = Path(__file__).resolve().parents[2] / "docs" / "studio-demo"



class OutputDirectoryExists(FileExistsError):
    """The initial output location already exists; no output was written."""


def create_output_directory(path):
    try:
        path.mkdir(exist_ok=False)
    except FileExistsError:
        raise OutputDirectoryExists("output-directory-exists") from None


def build_collection(paths, scope="all", *, reader=read_report):
    if scope not in SCOPES:
        raise ValueError("unsupported collection scope")
    expected = SCOPES[scope]
    if len(paths) != len(expected):
        raise ValueError("incorrect number of reports")

    reports = {}
    for path in paths:
        report = reader(path)
        identity = report["consumer"] if "consumer" in report else report["scenario"]
        if identity not in expected or identity in reports:
            raise ValueError("unexpected or repeated report")
        reports[identity] = report
    if set(reports) != set(expected):
        raise ValueError("incomplete collection")

    ordered = [reports[name] for name in expected]
    dashboard = render_many(ordered).encode("utf-8")
    files = {
        name + ".json": (json.dumps(reports[name], indent=2, sort_keys=True) + "\n").encode("utf-8")
        for name in expected
    }
    files["dashboard.html"] = dashboard
    status = max((report["status"] for report in ordered), key=EXIT.__getitem__)
    totals = {key: sum(report_counts(report)[key] for report in ordered)
              for key in ("tests", "passed", "failed", "skipped")}
    manifest = {
        "schema_version": 1,
        "scope": scope,
        "status": status,
        "totals": totals,
        "reports": [{"id": name, "status": reports[name]["status"], "file": name + ".json"}
                    for name in expected],
        "files": {name: {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
                  for name, data in files.items()},
    }
    return files, manifest


def collect(paths, output_dir, scope="all"):
    files, manifest = build_collection(paths, scope)
    # Validate and render all input before creating any output. Never overwrite.
    output = Path(output_dir)
    create_output_directory(output)
    for name, data in files.items():
        with (output / name).open("xb") as handle:
            handle.write(data)
    # Manifest is written last, so an incomplete collection cannot have
    # a normally completed manifest.
    with (output / "manifest.json").open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reports", nargs="*", type=Path)
    parser.add_argument("--demo", action="store_true", help="Re-collect the bundled recorded reports; do not execute tests")
    parser.add_argument("--scope", choices=SCOPES, default="all")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.demo and args.scope in ("network", "kasa-network", "ha-network", "extended"):
        parser.error("the recorded demo has no network report")
    if args.demo and args.reports:
        parser.error("--demo cannot be combined with report paths")
    if not args.demo and not args.reports:
        parser.error("supply report paths or --demo")
    paths = [DEMO / (name + ".json") for name in SCOPES[args.scope]] if args.demo else args.reports
    try:
        manifest = collect(paths, args.output_dir, args.scope)
    except OutputDirectoryExists:
        print("Output directory already exists. Choose a new --output-dir; previous reports were preserved.", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("Invalid or incomplete collection, or output error. A partial output directory may remain.",
              file=sys.stderr)
        return 2
    print(json.dumps({"status": manifest["status"], "reports": len(manifest["reports"]),
                      "dashboard": "dashboard.html", "manifest": "manifest.json"}, indent=2))
    return EXIT[manifest["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
