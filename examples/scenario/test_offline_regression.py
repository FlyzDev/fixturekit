"""Acceptance for the small offline climate regression prototype."""
from contextlib import redirect_stdout
import io
import json
import unittest

from examples.scenario.offline_regression import (KINDS, REQUEST, OrderedReplay,
                                                   main, read_state, run_case)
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

    def test_cli_json(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(main([]), 0)
        report = json.loads(output.getvalue())
        self.assertEqual(report["status"], "pass")
        self.assertEqual(len(report["scenarios"]), 2)


if __name__ == "__main__":
    unittest.main()
