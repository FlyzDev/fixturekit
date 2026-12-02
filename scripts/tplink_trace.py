"""Validate a small, synthetic, projected switch lifecycle for offline replay."""
import argparse
import json
from pathlib import Path

STAGES = (
    ("initial", "off", True, 0),
    ("external-on", "on", True, 1),
    ("service-off", "off", True, 0),
    ("disconnected", "unavailable", False, 0),
    ("recovered", "on", True, 1),
    ("polled-off", "off", True, 0),
    ("reloaded-on", "on", True, 1),
)
NAME = "switch-trace.json"


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def load(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular trace file")
    with path.open("rb") as handle:
        raw = handle.read(16385)
    if len(raw) > 16384:
        raise ValueError("oversized trace")
    validate(json.loads(raw, object_pairs_hook=unique_pairs))
    return raw


def validate(trace):
    if (type(trace) is not dict or set(trace) != {"schema_version", "observations"}
            or type(trace["schema_version"]) is not int or trace["schema_version"] != 1
            or type(trace["observations"]) is not list
            or len(trace["observations"]) != len(STAGES)):
        raise ValueError("invalid trace schema")
    for observed, (stage, state, available, relay) in zip(trace["observations"], STAGES):
        expected = {"stage": stage, "state": state, "available": available,
                    "fixture": {"schema_version": 1, "profile": "synthetic-tplink-switch",
                                "data": {"relay_state": relay}}}
        if observed != expected:
            raise ValueError("unexpected switch observation")
        if (type(observed["available"]) is not bool
                or type(observed["fixture"]["schema_version"]) is not int
                or type(observed["fixture"]["data"]["relay_state"]) is not int):
            raise ValueError("incorrect observation types")
    return trace["observations"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path)
    args = parser.parse_args()
    try:
        observations = validate(json.loads(load(args.trace)))
    except (ValueError, OSError, TypeError, KeyError, RecursionError):
        parser.exit(2, "Invalid synthetic switch trace.\n")
    # Only validated, fixed synthetic data is printed.
    for item in observations:
        relay = item["fixture"]["data"]["relay_state"]
        print(item["stage"], item["state"], "relay=" + str(relay),
              "fresh" if item["available"] else "cached")


if __name__ == "__main__":
    main()
