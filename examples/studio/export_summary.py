"""Export a verified Studio collection as a local, fixed-vocabulary Markdown summary."""
import argparse
from pathlib import Path
import sys

from .render_report import attention_details, next_steps, report_counts, report_title
from .verify_collection import verify_with_reports


def export(directory):
    result, reports = verify_with_reports(directory)
    totals = result["totals"]
    lines = [
        "## FixtureKit Studio summary",
        "",
        f"Collection status: **{result['report_status'].upper()}** · Scope: {result['scope']}",
        "",
        f"Recorded checks: {totals['tests']} · Passed: {totals['passed']} · "
        f"Failed: {totals['failed']} · Skipped: {totals['skipped']}",
        "",
        "| Report | Status | Passed / recorded | Failed | Skipped |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for report in reports:
        counts = report_counts(report)
        lines.append(f"| {report_title(report)} | {report['status'].upper()} | "
                     f"{counts['passed']}/{counts['tests']} | {counts['failed']} | "
                     f"{counts['skipped']} |")
    failing = [r for r in reports if r["status"] != "pass"]
    if failing:
        lines.extend(["", "### Needs attention", ""])
        for report in sorted(failing, key=lambda r: r["status"] != "error"):
            lines.append(f"- **{report_title(report)} ({report['status'].upper()}):** "
                         + "; ".join(attention_details(report)))
            lines.append(f"  - Suggested next step: {next_steps(report)}")
    lines.extend([
        "",
        "Collection bytes verified locally against the current viewer. "
        "This is a summary of supplied reports, not execution provenance.",
        "Recorded checks exclude unexecuted cases; expected rejections may be passing observations.",
        "Review before sharing. No raw logs, fixture values or local paths are included.",
        "",
    ])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--output", type=Path, help="New Markdown file; never overwrite")
    args = parser.parse_args(argv)
    try:
        summary = export(args.directory)
        if args.output is None:
            print(summary, end="")
        else:
            with args.output.open("xb") as f:
                f.write(summary.encode("utf-8"))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("Summary export failed. Verify the collection and choose a new output file.",
              file=sys.stderr)
        return 2
    # Success indicates export, not passing tests.
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
