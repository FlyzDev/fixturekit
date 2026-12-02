"""Compare two verified Studio collections offline, in caller-selected order."""
import argparse
import json
from pathlib import Path
import sys

from .render_report import ORDER, is_chaos, report_counts, report_title
from .verify_collection import verify_with_reports


def observations(report):
    if is_chaos(report):
        return {c["id"]: c["status"] for c in report["cases"]}
    if "consumer" in report:
        return {c["case"]: "pass" if c["matches_expected"] else "fail"
                for c in report["cases"]}
    stages = {s["name"]: s["status"] for s in report["stages"]}
    return {name: stages.get(name, "not-run") for name in ORDER}


def transition(before, after):
    if before == after:
        return "unchanged"
    if "not-run" in (before, after):
        return "not-comparable"
    if after == "error":
        return "new-error"
    if before == "error":
        return "execution-recovered" if after == "pass" else "failure-after-error"
    return "regression" if after == "fail" else "recovery"


def compare(baseline, current):
    a, old = verify_with_reports(baseline)
    b, new = verify_with_reports(current)
    return compare_verified(a, old, b, new)


def compare_verified(a, old, b, new):
    """Compare results already verified by the caller."""
    if a["scope"] != b["scope"]:
        raise ValueError("different collection scopes")
    changes = []
    for previous, latest in zip(old, new):
        identity = previous.get("consumer", previous.get("scenario"))
        if identity != latest.get("consumer", latest.get("scenario")):
            raise ValueError("different report identities")
        before, after = observations(previous), observations(latest)
        if before.keys() != after.keys():
            raise ValueError("different observation identities")
        entries = []
        for name in before:
            kind = transition(before[name], after[name])
            if kind != "unchanged":
                entries.append({"id": name, "before": before[name],
                                "after": after[name], "change": kind})
        status = transition(previous["status"], latest["status"])
        changes.append({
            "id": identity, "title": report_title(previous),
            "before": previous["status"], "after": latest["status"],
            "change": status, "before_counts": report_counts(previous),
            "after_counts": report_counts(latest),
            "report_data_changed": previous != latest, "observations": entries,
        })
    return {
        "schema_version": 1, "scope": a["scope"],
        "baseline_status": a["report_status"], "current_status": b["report_status"],
        "baseline_totals": a["totals"], "current_totals": b["totals"],
        "reports": changes,
        "limitations": [
            "Caller-selected order; no verified chronology or execution provenance.",
            "Climate observations are stages, not individual test cases.",
            "Unexecuted stages are not comparable; changed data does not establish a causal regression.",
        ],
    }


def markdown(result):
    lines = ["## FixtureKit Studio comparison", "",
             f"Scope: {result['scope']} · Baseline: {result['baseline_status'].upper()} · "
             f"Current: {result['current_status'].upper()}", "",
             "| Report | Baseline | Current | Transition | Passed / recorded (before → after) |",
             "| --- | --- | --- | --- | --- |"]
    for r in result["reports"]:
        a, b = r["before_counts"], r["after_counts"]
        change = r["change"]
        if change == "unchanged" and r["report_data_changed"]:
            change = "status unchanged; data changed"
        lines.append(f"| {r['title']} | {r['before'].upper()} | {r['after'].upper()} | "
                     f"{change} | {a['passed']}/{a['tests']} → {b['passed']}/{b['tests']} |")
    for r in result["reports"]:
        if r["observations"]:
            lines.extend(["", f"### {r['title']}", ""])
            for o in r["observations"]:
                lines.append(f"- {o['id']}: {o['before']} → {o['after']} ({o['change']})")
    lines.extend(["", *result["limitations"], ""])
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("current", type=Path)
    parser.add_argument("--format", choices=("markdown", "json", "html"), default="markdown")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        result = compare(args.baseline, args.current)
        if args.format == "html":
            from .comparison_view import render
            text = render(result)
        elif args.format == "json":
            text = json.dumps(result, indent=2) + "\n"
        else:
            text = markdown(result)
        if args.output is None:
            print(text, end="")
        else:
            with args.output.open("xb") as f:
                f.write(text.encode("utf-8"))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("Comparison failed. Use verified collections with the same scope and a new output file.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
