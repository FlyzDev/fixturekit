"""Fixed synthetic Cosa compatibility matrix, with observations not payloads."""
from copy import deepcopy
from dataclasses import dataclass
import json
from pathlib import Path
import subprocess
import sys

from custom_components.cosa_v2 import api
from examples.diff.compare import compare_synthetic
from iot_fixturekit import build_fixture, FixtureError
from iot_fixturekit.audit import audit_json

REVISION = "31f009a26f9fb556cd7de8e6a3b1716c8e1334a3"
ENDPOINT = "endpoint-test-1"


@dataclass(frozen=True)
class Case:
    id: str
    field: str
    category: str
    value: object = None
    remove: bool = False
    parser: str = "accept"
    projection: str = "accept"
    snapshot_field: str = ""
    snapshot_value: object = None


CASES = (
    Case("measurement-change", "temperature", "values_changed", 22.2,
         snapshot_field="room_temperature", snapshot_value=22.2),
    Case("numeric-representation", "humidity", "type_changes", 45.0,
         snapshot_field="humidity", snapshot_value=45.0),
    Case("string-temperature", "temperature", "type_changes", "21.2",
         parser="reject", projection="reject"),
    Case("boolean-temperature", "temperature", "type_changes", True,
         parser="reject", projection="reject"),
    Case("missing-temperature", "temperature", "dictionary_item_removed", remove=True,
         parser="reject", projection="reject"),
    Case("missing-humidity", "humidity", "dictionary_item_removed", remove=True,
         projection="reject", snapshot_field="humidity"),
    Case("null-humidity", "humidity", "type_changes", projection="reject",
         snapshot_field="humidity"),
    Case("unknown-mode", "mode", "values_changed", "synthetic-mode",
         projection="reject", snapshot_field="mode", snapshot_value="synthetic-mode"),
    Case("integer-mode", "mode", "type_changes", 123, parser="reject", projection="reject"),
    Case("different-identity", "id", "values_changed", "endpoint-test-2",
         parser="reject", projection="reject"),
    Case("out-of-policy-range", "temperature", "values_changed", 100.0,
         projection="reject", snapshot_field="room_temperature", snapshot_value=100.0),
    Case("extra-field", "synthetic_extra", "dictionary_item_added", {"flag": True},
         projection="filtered"),
)


def project(value, policy):
    fixture = build_fixture(value, policy, profile="cosa")
    if audit_json(fixture):
        raise RuntimeError("unexpected projection audit finding")
    return fixture["data"]


def load_baseline():
    root = Path(api.__file__).resolve().parents[2]
    revision = subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=True, timeout=10)
    status = subprocess.run(["git", "-C", str(root), "status", "--porcelain"],
                            capture_output=True, text=True, check=True, timeout=10)
    if revision.stdout.strip() != REVISION or status.stdout.strip():
        raise ValueError("consumer checkout is not the clean pinned revision")
    policy = json.loads((root / "tests/fixture_sources/cosa-endpoint-policy.json").read_text())
    baseline = json.loads((root / "tests/fixtures/cosa-endpoint.json").read_text())["data"]
    if api.parse_endpoint(baseline, ENDPOINT).room_temperature != 21.2:
        raise ValueError("unexpected baseline parser result")
    if project(baseline, policy) != baseline:
        raise ValueError("unexpected baseline projection")
    return baseline, policy


def observe(case, baseline, policy):
    changed = deepcopy(baseline)
    if case.remove:
        del changed["endpoint"][case.field]
    else:
        changed["endpoint"][case.field] = deepcopy(case.value)
    original = deepcopy(changed)
    differences = compare_synthetic(baseline, changed)
    normalized_matches = True
    try:
        snapshot = api.parse_endpoint(changed, ENDPOINT)
        parser = "accept"
        if case.snapshot_field:
            normalized_matches = getattr(snapshot, case.snapshot_field) == case.snapshot_value
    except api.CosaPayloadError:
        parser = "reject"
    try:
        projected = project(changed, policy)
        projection = "accept" if not compare_synthetic(changed, projected) else "filtered"
    except FixtureError:
        projection = "reject"
    if compare_synthetic(original, changed):
        raise RuntimeError("input mutated during comparison")
    if case.projection == "filtered" and projection == "filtered":
        normalized_matches = normalized_matches and not compare_synthetic(projected, baseline)
    matched = (differences == {case.category: 1} and parser == case.parser
               and projection == case.projection and normalized_matches)
    return {"case": case.id, "differences": differences, "parser": parser,
            "projection": projection, "matches_expected": matched}


def build_report():
    baseline, policy = load_baseline()
    cases = [observe(case, baseline, policy) for case in CASES]
    matched = sum(case["matches_expected"] for case in cases)
    return {
        "schema_version": 1, "consumer": "cosa", "revision": REVISION,
        "status": "pass" if matched == len(CASES) else "fail",
        "summary": {"cases": len(CASES), "matched": matched,
                    "parser_rejected": sum(c["parser"] == "reject" for c in cases),
                    "projection_rejected": sum(c["projection"] == "reject" for c in cases),
                    "projection_filtered": sum(c["projection"] == "filtered" for c in cases)},
        "cases": cases,
    }


def main():
    try:
        report = build_report()
    except (OSError, ValueError, RuntimeError, KeyError, TypeError,
            api.CosaPayloadError, FixtureError, subprocess.SubprocessError):
        print("Compatibility observation incomplete; no report emitted.", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
