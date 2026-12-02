"""Regressions for actual observations and report status."""
import io
import json
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from examples.diff.kasa import compatibility as compat


class EnergyReportTests(unittest.TestCase):
    def test_actual_observations(self):
        report = compat.build_report()
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["summary"], {"cases": 12, "matched": 12, "normalized": 9,
                         "invalid": 2, "conversion_errors": 1, "projection_rejected": 3,
                         "projection_filtered": 0, "projection_not_run": 3})

    def test_report_contains_no_measurements(self):
        raw = json.dumps(compat.build_report())
        for token in ("power_mw", "12500", "12.5", "230000", "synthetic_extra"):
            self.assertNotIn(token, raw)

    def test_normalized_value_mismatch(self):
        with patch.object(compat, "read_measurements",
                          return_value=("normalized", {**compat.LEGACY, "power": 42.0})):
            row = compat.observe(compat.CASES[0])
        self.assertFalse(row["matches_expected"])

    def test_invalid_never_projects(self):
        with patch.object(compat, "project") as project:
            row = compat.observe(compat.CASES[6])
        project.assert_not_called()
        self.assertEqual(row["projection"], "not-run")
        self.assertTrue(row["matches_expected"])

    def test_error_exit_without_payload(self):
        with patch.object(compat, "version", return_value="unexpected"), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(compat.main(), 2)
        self.assertFalse(out.getvalue())
        self.assertNotIn("unexpected", err.getvalue())

    def test_mismatch_exit(self):
        original = compat.observe
        def observe(case):
            row = original(case)
            if case.id == "unit-rename":
                row["matches_expected"] = False
            return row
        with patch.object(compat, "observe", side_effect=observe), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(compat.main(), 1)
        self.assertEqual(json.loads(out.getvalue())["summary"]["matched"], 11)
