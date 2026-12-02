"""Step diagnostics must locate failures without exposing snapshots."""
import json
from pathlib import Path
import unittest

from examples.scenario.offline_regression import read_state
from examples.scenario.step_diagnostics import diagnose
from iot_fixturekit import FixtureError


class StepDiagnosticsTests(unittest.TestCase):
    def document(self):
        return json.loads(Path(__file__).with_name("climate-timed.json").read_text())

    def test_pass_timeline(self):
        report = diagnose(self.document())
        self.assertEqual(report["status"], "pass")
        self.assertEqual([s["elapsed_ms"] for s in report["steps"]], [0, 1000, 30000, 31000])
        self.assertEqual([s["status"] for s in report["steps"]], ["pass"] * 4)

    def test_mismatch_located_without_values(self):
        document = self.document()
        document["steps"][-1]["expected"]["temperature"] = 24
        report = diagnose(document)
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["steps"][-1], {"step": 4, "elapsed_ms": 31000,
            "status": "fail", "reason": "expectation-mismatch", "differences": {"values_changed": 1}})
        self.assertNotIn("temperature", json.dumps(report))

    def test_reader_failure_marks_remaining_not_run(self):
        def reader(session):
            if session.monotonic_ms() == 1000:
                raise FixtureError("sensitive sentinel")
            return read_state(session)
        report = diagnose(self.document(), reader)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["steps"][1]["reason"], "reader-error")
        self.assertEqual(report["steps"][2:], [{"step": 3, "status": "not-run"}, {"step": 4, "status": "not-run"}])
        self.assertNotIn("sentinel", json.dumps(report))

    def test_missing_consumption(self):
        report = diagnose(self.document(), lambda session: {"status": "unavailable"})
        self.assertEqual(report["steps"][0]["reason"], "unexpected-frame-count")

    def test_invalid_manifest(self):
        self.assertEqual(diagnose({})["steps"], [])

    def test_switch(self):
        document = json.loads(Path(__file__).with_name("switch-custom.json").read_text())
        self.assertEqual(diagnose(document)["status"], "pass")
