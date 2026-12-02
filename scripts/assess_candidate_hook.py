"""Assess the exact unpublished Alpha 10 hook separately from public dependencies."""
import argparse
import json
from pathlib import Path

from audit_dependency_lock import assess, canonical, inventory_entries

CANDIDATE = "0.1.0a10"
NAME = "iot-fixturekit"


def assess_candidate(inventory, report):
    expected = inventory_entries(inventory)
    if set(expected) != {NAME, "pip"} or expected[NAME] != CANDIDATE:
        raise ValueError("unexpected candidate hook inventory")
    candidate = [row for row in report["dependencies"] if canonical(row["name"]) == NAME]
    if len(candidate) != 1:
        raise ValueError("missing or duplicated candidate advisory entry")
    row = candidate[0]
    if "skip_reason" not in row:
        return {**assess(inventory, report), "unpublished_candidate": None}
    reason = f"Dependency not found on PyPI and could not be audited: {NAME} ({CANDIDATE})"
    if row["skip_reason"] != reason or set(row) != {"name", "skip_reason"}:
        raise ValueError("unexpected candidate advisory skip")
    external = {"dependencies": [r for r in report["dependencies"] if canonical(r["name"]) != NAME]}
    result = assess(f"pip=={expected['pip']}\n", external)
    return {**result, "unpublished_candidate": f"{NAME}=={CANDIDATE}"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inventory", type=Path)
    parser.add_argument("report", type=Path)
    args = parser.parse_args()
    summary = assess_candidate(args.inventory.read_text(encoding="utf-8"),
                               json.loads(args.report.read_text(encoding="utf-8")))
    print(json.dumps(summary, sort_keys=True))
    return int(summary["affected"] != 0)


if __name__ == "__main__":
    raise SystemExit(main())
