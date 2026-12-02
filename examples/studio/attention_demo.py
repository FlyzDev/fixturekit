"""Build an explicitly authored failure demonstration, not execution evidence."""
import argparse
from pathlib import Path
import tempfile

from .collect_reports import DEMO, SCOPES, collect
from .render_report import read_report
import json


def build(output):
    reports = {name: read_report(DEMO / (name + ".json"))
               for name in SCOPES["all"]}
    climate = reports["climate-recovery"]
    climate.update(status="error", stages=[
        {"name": "environment", "status": "error",
         "reason": "stage-execution-failed"}])
    cosa = reports["cosa"]
    cosa["cases"][0]["matches_expected"] = False
    cosa["summary"]["matched"] -= 1
    cosa["status"] = "fail"
    # Frozen sensor and Kasa are unchanged recorded pass observations.
    # This mixed collection as a whole is authored, not a CI result.
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for name, report in reports.items():
            path = Path(tmp) / (name + ".json")
            path.write_text(json.dumps(report), encoding="utf-8")
            paths.append(path)
        return collect(paths, output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    manifest = build(args.output_dir)
    print("Authored demonstration, not execution evidence:", manifest["totals"])


if __name__ == "__main__":
    main()
