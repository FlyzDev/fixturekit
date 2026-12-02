"""Run two bundled synthetic climate regression scenarios without Home Assistant."""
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=(*KINDS, "all"), default="all")
    args = parser.parse_args(argv)
    results = [run_case(kind) for kind in (KINDS if args.scenario == "all" else (args.scenario,))]
    code = 2 if any(r["status"] == "error" for r in results) else 1 if any(
        r["status"] == "fail" for r in results) else 0
    print(json.dumps({"schema_version": 1, "status": ("pass", "fail", "error")[code],
                      "scenarios": results}, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
