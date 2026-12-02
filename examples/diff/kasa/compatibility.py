"""Observed compatibility matrix for fixed synthetic energy representations."""
from copy import deepcopy
from dataclasses import dataclass
from importlib.metadata import version
import json
import sys

from examples.diff.compare import compare_synthetic
from examples.diff.kasa.measurements import LEGACY, SCALED, read_measurements, project
from iot_fixturekit import FixtureError

VERSION = "0.13.0"


@dataclass(frozen=True)
class Case:
    id: str
    baseline: dict
    changed: dict
    differences: dict
    outcome: str
    projection: str
    expected_values: dict | None = None


CASES = (
    Case("unit-rename", LEGACY, SCALED,
         {"dictionary_item_added": 4, "dictionary_item_removed": 4},
         "normalized", "accept", LEGACY),
    Case("legacy-measurement", LEGACY, {**LEGACY, "power": 25.0},
         {"values_changed": 1}, "normalized", "accept", {**LEGACY, "power": 25.0}),
    Case("scaled-measurement", SCALED, {**SCALED, "power_mw": 25000},
         {"values_changed": 1}, "normalized", "accept", {**LEGACY, "power": 25.0}),
    Case("numeric-representation", LEGACY, {**LEGACY, "voltage": 230},
         {"type_changes": 1}, "normalized", "accept", {**LEGACY, "voltage": 230}),
    Case("missing-current", LEGACY, {k: v for k, v in LEGACY.items() if k != "current"},
         {"dictionary_item_removed": 1}, "normalized", "reject", {**LEGACY, "current": None}),
    Case("null-current", SCALED, {**SCALED, "current_ma": None},
         {"type_changes": 1}, "normalized", "reject", {**LEGACY, "current": None}),
    Case("legacy-string", LEGACY, {**LEGACY, "power": "12.5"},
         {"type_changes": 1}, "invalid", "not-run"),
    Case("scaled-string", SCALED, {**SCALED, "power_mw": "12500"},
         {"type_changes": 1}, "error", "not-run"),
    Case("legacy-boolean", LEGACY, {**LEGACY, "power": True},
         {"type_changes": 1}, "invalid", "not-run"),
    Case("out-of-policy-range", LEGACY, {**LEGACY, "power": -1.0},
         {"values_changed": 1}, "normalized", "reject", {**LEGACY, "power": -1.0}),
    Case("extra-field", LEGACY, {**LEGACY, "synthetic_extra": True},
         {"dictionary_item_added": 1}, "normalized", "accept", LEGACY),
    Case("conflicting-units", SCALED, {**SCALED, "power": 99.0},
         {"dictionary_item_added": 1}, "normalized", "accept", {**LEGACY, "power": 99.0}),
)


def observe(case):
    before, after = deepcopy(case.baseline), deepcopy(case.changed)
    differences = compare_synthetic(before, after)
    outcome, values = read_measurements(after)
    projection = "not-run"
    value_match = values is None
    if outcome == "normalized":
        value_match = not compare_synthetic(values, case.expected_values)
        try:
            projected = project(values)
            projection = "accept" if not compare_synthetic(values, projected) else "filtered"
        except FixtureError:
            projection = "reject"
    elif outcome not in ("invalid", "error"):
        raise ValueError("unsupported normalization outcome")
    if compare_synthetic(before, case.baseline) or compare_synthetic(after, case.changed):
        raise RuntimeError("comparison mutated a snapshot")
    return {"case": case.id, "differences": differences, "normalization": outcome,
            "projection": projection,
            "matches_expected": (differences == case.differences
                                 and outcome == case.outcome and projection == case.projection
                                 and value_match)}


def build_report():
    if version("python-kasa") != VERSION:
        raise ValueError("unsupported consumer version")
    if read_measurements(LEGACY) != ("normalized", LEGACY):
        raise ValueError("unexpected legacy baseline")
    if read_measurements(SCALED) != ("normalized", LEGACY):
        raise ValueError("unexpected scaled baseline")
    if project(LEGACY) != LEGACY:
        raise ValueError("unexpected projection baseline")
    rows = [observe(case) for case in CASES]
    matched = sum(row["matches_expected"] for row in rows)
    return {"schema_version": 1, "consumer": "kasa-energy", "version": VERSION,
            "status": "pass" if matched == len(rows) else "fail",
            "summary": {"cases": len(rows), "matched": matched,
                        "normalized": sum(r["normalization"] == "normalized" for r in rows),
                        "invalid": sum(r["normalization"] == "invalid" for r in rows),
                        "conversion_errors": sum(r["normalization"] == "error" for r in rows),
                        "projection_rejected": sum(r["projection"] == "reject" for r in rows),
                        "projection_filtered": sum(r["projection"] == "filtered" for r in rows),
                        "projection_not_run": sum(r["projection"] == "not-run" for r in rows)},
            "cases": rows}


def main():
    try:
        report = build_report()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError, FixtureError):
        print("Energy compatibility observation incomplete; no report emitted.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
