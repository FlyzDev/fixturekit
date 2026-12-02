from copy import deepcopy
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from examples.diff.cosa import compatibility as compat


class CompatibilityReportTests(unittest.TestCase):
    def test_actual_observations(self):
        report = compat.build_report()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["summary"], {
            "cases": 12, "matched": 12, "parser_rejected": 5,
            "projection_rejected": 9, "projection_filtered": 1,
        })
        self.assertEqual([c["case"] for c in report["cases"]], [c.id for c in compat.CASES])
        self.assertTrue(all(c["matches_expected"] for c in report["cases"]))

    def test_report_omits_payload_and_exception_text(self):
        output = json.dumps(compat.build_report())
        for text in ("endpoint-test-1", "endpoint-test-2", "21.2", "22.2",
                     "synthetic-mode", "homeTemperature", "authToken", "root["):
            self.assertNotIn(text, output)

    def test_unexpected_observation_is_not_pass(self):
        baseline, policy = compat.load_baseline()
        original = deepcopy(baseline)
        with patch.object(compat.api, "parse_endpoint", side_effect=compat.api.CosaPayloadError):
            row = compat.observe(compat.CASES[0], baseline, policy)
        self.assertEqual(row["parser"], "reject")
        self.assertFalse(row["matches_expected"])
        self.assertEqual(baseline, original)

    def test_unexpected_runtime_failure_produces_no_report(self):
        output, errors = io.StringIO(), io.StringIO()
        with patch.object(compat, "build_report", side_effect=RuntimeError("private synthetic marker")), \
                redirect_stdout(output), redirect_stderr(errors):
            self.assertEqual(compat.main(), 2)
        self.assertEqual(output.getvalue(), "")
        self.assertNotIn("private synthetic marker", errors.getvalue())

    def test_report_mismatch_exit_code(self):
        baseline, policy = compat.load_baseline()
        with patch.object(compat, "load_baseline", return_value=(baseline, policy)), \
                patch.object(compat.api, "parse_endpoint", side_effect=compat.api.CosaPayloadError), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(compat.main(), 1)
        report = json.loads(output.getvalue())
        self.assertEqual(report["status"], "fail")
        self.assertEqual(report["summary"]["matched"], 5)
        self.assertEqual(report["summary"]["parser_rejected"], 12)

    def test_baseline_parser_error_emits_no_report(self):
        with patch.object(compat, "build_report", side_effect=compat.api.CosaPayloadError("hidden")), \
                redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(compat.main(), 2)
        self.assertEqual(output.getvalue(), "")
        self.assertNotIn("hidden", errors.getvalue())

    def test_dirty_or_wrong_revision_rejected(self):
        from subprocess import CompletedProcess
        for revision, status in (("wrong", ""), (compat.REVISION, " M test.py")):
            with self.subTest(revision=revision, status=status), patch.object(
                    compat.subprocess, "run", side_effect=[
                        CompletedProcess([], 0, stdout=revision),
                        CompletedProcess([], 0, stdout=status),
                    ]):
                with self.assertRaises(ValueError):
                    compat.load_baseline()
