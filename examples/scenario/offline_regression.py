"""Run reviewed synthetic device regression scenarios without Home Assistant."""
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
SWITCH_REQUEST = ("GET", "/synthetic/switch")
POLICY = {"type": "object", "fields": {
    "temperature": {"type": "number", "min": 18, "max": 26},
}}


class OrderedReplay:
    def __init__(self, frames, identity=REQUEST):
        self.frames = deque(frames)
        self.identity = identity
        self._elapsed_ms = 0

    def monotonic_ms(self):
        """Deterministic elapsed time, independent of the host clock."""
        return self._elapsed_ms

    def advance(self, milliseconds):
        if (type(milliseconds) is not int or not 0 <= milliseconds <= MAX_ADVANCE_MS
                or self._elapsed_ms + milliseconds > MAX_ELAPSED_MS):
            raise FixtureError("invalid virtual clock advance")
        self._elapsed_ms += milliseconds

    def request(self, identity):
        if identity != self.identity or not self.frames:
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
MAX_ADVANCE_MS = 120_000
MAX_ELAPSED_MS = 600_000


def temperature(value):
    if type(value) not in (int, float) or not -50 <= value <= 100:
        raise FixtureError("invalid synthetic temperature")
    return value


def relay_state(value):
    if type(value) is not int or value not in (0, 1):
        raise FixtureError("invalid synthetic relay state")
    return value


def read_switch(session):
    frame = session.request(SWITCH_REQUEST)
    if frame.status == 503:
        return {"status": "unavailable"}
    if frame.status != 200:
        raise FixtureError("unexpected response status")
    return {"status": "on" if relay_state(json.loads(frame.body)["relay_state"]) else "off"}


def manifest_device(document):
    if (type(document) is not dict or set(document) not in (
            {"schema_version", "steps"}, {"schema_version", "steps", "device"})
            or type(document["schema_version"]) is not int or document["schema_version"] != 1):
        raise FixtureError("invalid offline manifest")
    device = document.get("device", "climate")
    if type(device) is not str or device not in ("climate", "switch"):
        raise FixtureError("unsupported device")
    return device


def load_manifest(document):
    """Validate fixed device protocols with independent responses and expectations."""
    device = manifest_device(document)
    steps = document["steps"]
    if type(steps) is not list or not 1 <= len(steps) <= MAX_STEPS:
        raise FixtureError("invalid step count")
    frames, expected = [], []
    field, validator, bounds = (("temperature", temperature, (-50, 100)) if device == "climate"
                                else ("relay_state", relay_state, (0, 1)))
    policy = {"type": "object", "fields": {
        field: {"type": "number", "min": bounds[0], "max": bounds[1]},
    }}
    clock = OrderedReplay([])
    for step in steps:
        if type(step) is not dict or set(step) not in (
                {"response", "expected"}, {"response", "expected", "advance_ms"}):
            raise FixtureError("invalid offline step")
        clock.advance(step.get("advance_ms", 0))
        response, state = step["response"], step["expected"]
        if type(response) is not dict or type(response.get("status")) is not int:
            raise FixtureError("invalid response")
        if response["status"] == 200 and set(response) == {"status", field}:
            frame = reviewed_json_frame({field: validator(response[field])},
                                        policy, profile="offline-" + device)
        elif response["status"] == 503 and set(response) == {"status"}:
            frame = fault_frame("unavailable")
        else:
            raise FixtureError("unsupported response")
        if type(state) is not dict:
            raise FixtureError("invalid expected state")
        if device == "switch" and set(state) == {"status"} and state.get("status") in ("on", "off"):
            state = {"status": state["status"]}
        elif device == "climate" and state.get("status") == "available" and set(state) == {"status", "temperature"}:
            state = {"status": "available", "temperature": temperature(state["temperature"])}
        elif state.get("status") == "unavailable" and set(state) == {"status"}:
            state = {"status": "unavailable"}
        else:
            raise FixtureError("invalid expected state")
        frames.append(frame)
        expected.append(state)
    return frames, expected


def run_manifest(path, reader=None):
    try:
        document = read_json(path)
    except (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError):
        return {"kind": "custom-climate", "status": "error", "stage": "manifest"}
    return run_document(document, reader)


def run_document(document, reader=None):
    """Run an already parsed, reviewed synthetic manifest without file I/O."""
    stage = "manifest"
    kind = "custom-climate"
    try:
        device = manifest_device(document)
        kind = "custom-" + device
        frames, expected = load_manifest(document)
        stage = "replay"
        identity, default_reader = (REQUEST, read_state) if device == "climate" else (SWITCH_REQUEST, read_switch)
        session = OrderedReplay(frames, identity)
        reader = default_reader if reader is None else reader
        observed = []
        for step in document["steps"]:
            session.advance(step.get("advance_ms", 0))
            observed.append(reader(session))
        if session.frames:
            raise FixtureError("incomplete replay")
        stage = "comparison"
        differences = compare_synthetic(expected, observed)
        if differences:
            return {"kind": kind, "status": "fail", "stage": stage,
                    "differences": differences}
        result = {"kind": kind, "status": "pass", "observations": len(observed),
                  "differences": {}}
        if any("advance_ms" in step for step in document["steps"]):
            result["virtual_elapsed_ms"] = session.monotonic_ms()
        return result
    except (FixtureError, ValueError, OSError, TypeError, KeyError, RecursionError):
        return {"kind": kind, "status": "error", "stage": stage}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group()
    choice.add_argument("--scenario", choices=(*KINDS, "all"), default="all")
    choice.add_argument("--manifest", type=Path, help="reviewed synthetic device JSON")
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
