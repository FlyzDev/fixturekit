"""Acceptance for the small offline climate regression prototype."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import tempfile
import json
import unittest

from examples.scenario.offline_regression import (KINDS, REQUEST, SWITCH_REQUEST, OrderedReplay,
                                                   load_manifest, main, read_state, read_switch, run_case, run_manifest)
from examples.replay.replay_contract import fault_frame
from iot_fixturekit import FixtureError


class OfflineRegressionTests(unittest.TestCase):
    def test_both_bundled_scenarios(self):
        for kind in KINDS:
            self.assertEqual(run_case(kind), {"kind": kind, "status": "pass",
                                             "observations": 3, "differences": {}})

    def test_cached_value_during_outage_is_detected(self):
        def stale(session):
            state = read_state(session)
            return {"status": "available", "temperature": 20} if state["status"] == "unavailable" else state
        result = run_case("climate-recovery", stale)
        self.assertEqual(result["status"], "fail")
        self.assertTrue(result["differences"])
        self.assertNotIn("temperature", json.dumps(result))

    def test_stuck_frozen_reading_is_detected(self):
        def stuck(session):
            read_state(session)
            return {"status": "available", "temperature": 20}
        result = run_case("climate-frozen", stuck)
        self.assertEqual(result["status"], "fail")
        self.assertEqual(result["differences"], {"values_changed": 1})

    def test_wrong_request_does_not_consume(self):
        session = OrderedReplay([fault_frame("unavailable")])
        with self.assertRaises(FixtureError):
            session.request(("POST", REQUEST[1]))
        self.assertEqual(len(session.frames), 1)
        self.assertEqual(session.request(REQUEST).status, 503)
        with self.assertRaises(FixtureError):
            session.request(REQUEST)

    def test_incomplete_replay_rejected(self):
        result = run_case("climate-recovery", lambda session: {"status": "unavailable"})
        self.assertEqual(result, {"kind": "climate-recovery", "status": "error", "stage": "replay"})

    def test_custom_manifest(self):
        path = Path(__file__).with_name("climate-custom.json")
        self.assertEqual(run_manifest(path), {"kind": "custom-climate", "status": "pass",
                                              "observations": 4, "differences": {}})
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main(["--manifest", str(path)]), 0)
        self.assertEqual(json.loads(output.getvalue())["scenarios"][0]["observations"], 4)

    def test_manifest_independent_expectations_detect_drift(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-name.json"
            document = {"schema_version": 1, "steps": [
                {"response": {"status": 200, "temperature": 19},
                 "expected": {"status": "available", "temperature": 20}}]}
            path.write_text(json.dumps(document), encoding="utf-8")
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(["--manifest", str(path)]), 1)
            report = json.loads(output.getvalue())
            self.assertEqual(report["scenarios"][0]["differences"], {"values_changed": 1})
            self.assertNotIn("private-name", output.getvalue())
            self.assertNotIn("temperature", output.getvalue())

    def test_manifest_rejects_unknown_fields_invalid_types_and_limits(self):
        step = {"response": {"status": 503}, "expected": {"status": "unavailable"}}
        invalid = [
            {"schema_version": True, "steps": [step]},
            {"schema_version": 1, "steps": []},
            {"schema_version": 1, "steps": [step] * 33},
            {"schema_version": 1, "steps": [step], "command": "demo"},
        ]
        for response, expected in [
            ({"status": 200, "temperature": True}, step["expected"]),
            ({"status": 200, "temperature": 101}, step["expected"]),
            ({"status": 503, "temperature": 20}, step["expected"]),
            ({"status": 401}, step["expected"]),
            ({"status": 503, "url": "demo"}, step["expected"]),
            (step["response"], {"status": "unavailable", "temperature": 20}),
            (step["response"], {"status": "available", "temperature": float("nan")}),
        ]:
            invalid.append({"schema_version": 1, "steps": [{"response": response, "expected": expected}]})
        for document in invalid:
            with self.assertRaises(FixtureError):
                load_manifest(document)
        self.assertEqual(len(load_manifest({"schema_version": 1, "steps": [step] * 32})[0]), 32)

    def test_manifest_invalid_json_and_missing_file_are_fixed_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-name.json"
            expected = {"kind": "custom-climate", "status": "error", "stage": "manifest"}
            self.assertEqual(run_manifest(path), expected)
            path.write_text('{"schema_version":1,"schema_version":1,"steps":[]}', encoding="utf-8")
            self.assertEqual(run_manifest(path), expected)
            output = io.StringIO()
            with redirect_stdout(output):
                self.assertEqual(main(["--manifest", str(path)]), 2)
            self.assertNotIn("private-name", output.getvalue())

    def test_switch_manifest_and_cached_on_regression(self):
        path = Path(__file__).with_name("switch-custom.json")
        self.assertEqual(run_manifest(path), {"kind": "custom-switch", "status": "pass",
                                             "observations": 4, "differences": {}})
        def stale(session):
            state = read_switch(session)
            return {"status": "on"} if state["status"] == "unavailable" else state
        self.assertEqual(run_manifest(path, stale)["status"], "fail")

    def test_switch_protocol_rejects_invalid_payloads(self):
        for response, expected in [
            ({"status": 200, "relay_state": True}, {"status": "on"}),
            ({"status": 200, "relay_state": 1.0}, {"status": "on"}),
            ({"status": 200, "relay_state": 2}, {"status": "on"}),
            ({"status": 200, "temperature": 20}, {"status": "on"}),
            ({"status": 503, "relay_state": 1}, {"status": "unavailable"}),
            ({"status": 503}, {"status": "available", "temperature": 20}),
        ]:
            with self.assertRaises(FixtureError):
                load_manifest({"schema_version": 1, "device": "switch", "steps": [
                    {"response": response, "expected": expected}]})
        with self.assertRaises(FixtureError):
            load_manifest({"schema_version": 1, "device": "arbitrary", "steps": []})

    def test_switch_request_is_not_climate_request(self):
        session = OrderedReplay([fault_frame("unavailable")], SWITCH_REQUEST)
        with self.assertRaises(FixtureError):
            session.request(REQUEST)
        self.assertEqual(read_switch(session), {"status": "unavailable"})
        self.assertFalse(session.frames)

    def test_virtual_clock_observations_and_stale_cache(self):
        path = Path(__file__).with_name("climate-timed.json")
        times = []
        def record(session):
            times.append(session.monotonic_ms())
            return read_state(session)
        result = run_manifest(path, record)
        self.assertEqual(result, {"kind": "custom-climate", "status": "pass",
                                  "observations": 4, "differences": {}, "virtual_elapsed_ms": 31000})
        self.assertEqual(times, [0, 1000, 30000, 31000])
        def stale(session):
            state = read_state(session)
            if state["status"] == "unavailable" and session.monotonic_ms() < 5000:
                return {"status": "available", "temperature": 19}
            return state
        self.assertEqual(run_manifest(path, stale)["status"], "fail")

    def test_virtual_clock_bounds_and_no_mutation_on_rejection(self):
        session = OrderedReplay([])
        for invalid in (-1, True, 1.5, 120001):
            with self.assertRaises(FixtureError):
                session.advance(invalid)
        self.assertEqual(session.monotonic_ms(), 0)
        for _ in range(5):
            session.advance(120000)
        with self.assertRaises(FixtureError):
            session.advance(1)
        self.assertEqual(session.monotonic_ms(), 600000)
        step = {"response": {"status": 503}, "expected": {"status": "unavailable"}}
        for invalid in (-1, True, 1.5, 120001):
            with self.assertRaises(FixtureError):
                load_manifest({"schema_version": 1, "steps": [dict(step, advance_ms=invalid)]})
        with self.assertRaises(FixtureError):
            load_manifest({"schema_version": 1, "steps": [dict(step, advance_ms=120000)] * 6})

    def test_cli_json(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main([]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(report["scenarios"]), 2)


if __name__ == "__main__":
    unittest.main()
