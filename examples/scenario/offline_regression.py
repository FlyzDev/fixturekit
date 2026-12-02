"""Run reviewed synthetic climate regression scenarios without Home Assistant."""
import argparse
from collections import deque
import json
from pathlib import Path

from iot_fixturekit import FixtureError
from iot_fixturekit.cli import read_json
from examples.diff.compare import compare_synthetic
from examples.replay.replay_contract import fault_frame, reviewed_json_frame
from examples.scenario.scenario_contract import load_scenario

KINDS = ("climate-recovery", "climate-frozen")
REQUEST = ("GET", "/synthetic/climate")
POLICY = {"type": "object", "fields": {
    "temperature": {"type": "number", "min": 18, "max": 26},
}}


class OrderedReplay:
    def __init__(self, frames):
        self.frames = deque(frames)

    def request(self, identity):
        if identity != REQUEST or not self.frames:
            raise FixtureError("unexpected replay request")
        return self.frames.popleft()


def read_state(session):
    frame = session.request(REQUEST)
    if frame.status == 503:
        return {"status": "unavailable"}
    if frame.status != 200:
        raise FixtureError("unexpected response status")
    return {"status": "available", "temperature": json.loads(frame.body)["temperature"]}


def run_case(kind, reader=read_state):
    if kind not in KINDS:
        raise ValueError("unsupported bundled scenario")
    stage = "scenario"
    try:
        scenario = load_scenario(read_json(Path(__file__).with_name(kind + ".json")))
        if scenario.kind != kind:
            raise FixtureError("scenario identity mismatch")
        stage = "projection"
        first = reviewed_json_frame({"temperature": 20, "unused": 99}, POLICY,
                                    profile="offline-climate")
        recovered = reviewed_json_frame({"temperature": 22}, POLICY,
                                        profile="offline-climate")
        available = {"status": "available", "temperature": 20}
        final = {"status": "available", "temperature": 22}
        if kind == "climate-recovery":
            middle_frame = fault_frame("unavailable")
            middle = {"status": "unavailable"}
        else:
            middle_frame = first
            middle = dict(available)
        expected = [available, middle, final]
        scenario.verify_timeline(expected)
        stage = "replay"
        session = OrderedReplay([first, middle_frame, recovered])
        observed = [reader(session) for _ in expected]
        if session.frames:
            raise FixtureError("incomplete replay")
        stage = "comparison"
        differences = compare_synthetic(expected, observed)
        if differences:
            return {"kind": kind, "status": "fail", "stage": stage,
                    "differences": differences}
        stage = "timeline"
        scenario.verify_timeline(observed)
        return {"kind": kind, "status": "pass", "observations": len(observed),
                "differences": {}}
    except (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError):
        return {"kind": kind, "status": "error", "stage": stage}


MAX_STEPS = 32


def temperature(value):
    if type(value) not in (int, float) or not -50 <= value <= 100:
        raise FixtureError("invalid synthetic temperature")
    return value


def load_manifest(document):
    """Validate a fixed climate protocol; inputs and expected states are independent."""
    if (type(document) is not dict or set(document) != {"schema_version", "steps"}
            or type(document["schema_version"]) is not int or document["schema_version"] != 1):
        raise FixtureError("invalid offline manifest")
    steps = document["steps"]
    if type(steps) is not list or not 1 <= len(steps) <= MAX_STEPS:
        raise FixtureError("invalid step count")
    frames, expected = [], []
    policy = {"type": "object", "fields": {
        "temperature": {"type": "number", "min": -50, "max": 100},
    }}
    for step in steps:
        if type(step) is not dict or set(step) != {"response", "expected"}:
            raise FixtureError("invalid offline step")
        response, state = step["response"], step["expected"]
        if type(response) is not dict or type(response.get("status")) is not int:
            raise FixtureError("invalid response")
        if response["status"] == 200 and set(response) == {"status", "temperature"}:
            frame = reviewed_json_frame({"temperature": temperature(response["temperature"])},
                                        policy, profile="offline-climate")
        elif response["status"] == 503 and set(response) == {"status"}:
            frame = fault_frame("unavailable")
        else:
            raise FixtureError("unsupported response")
        if type(state) is not dict:
            raise FixtureError("invalid expected state")
        if state.get("status") == "available" and set(state) == {"status", "temperature"}:
            state = {"status": "available", "temperature": temperature(state["temperature"])}
        elif state.get("status") == "unavailable" and set(state) == {"status"}:
            state = {"status": "unavailable"}
        else:
            raise FixtureError("invalid expected state")
        frames.append(frame)
        expected.append(state)
    return frames, expected


def run_manifest(path, reader=read_state):
    stage = "manifest"
    try:
        frames, expected = load_manifest(read_json(path))
        stage = "replay"
        session = OrderedReplay(frames)
        observed = [reader(session) for _ in expected]
        if session.frames:
            raise FixtureError("incomplete replay")
        stage = "comparison"
        differences = compare_synthetic(expected, observed)
        if differences:
            return {"kind": "custom-climate", "status": "fail", "stage": stage,
                    "differences": differences}
        return {"kind": "custom-climate", "status": "pass", "observations": len(observed),
                "differences": {}}
    except (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError):
        return {"kind": "custom-climate", "status": "error", "stage": stage}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--scenario", choices=(*KINDS, "all"), default="all")
    choice.add_argument("--manifest", type=Path, help="reviewed synthetic climate JSON")
    args = parser.parse_args(argv)
    results = ([run_manifest(args.manifest)] if args.manifest is not None else
               [run_case(kind) for kind in (KINDS if args.scenario == "all" else (args.scenario,))])
    code = 2 if any(r["status"] == "error" for r in results) else 1 if any(
        r["status"] == "fail" for r in results) else 0
    print(json.dumps({"schema_version": 1, "status": ("pass", "fail", "error")[code],
                      "scenarios": results}, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
