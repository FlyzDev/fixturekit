"""Validate fixed Kasa reports without optional dependencies."""
from copy import deepcopy
import unittest

from examples.studio import kasa_view
from examples.studio.render_report import render, render_many
from test_compatibility_view import report as cosa_report
from test_render_report import report as climate_report


def report():
    rows = [{"case": name, "differences": deepcopy(diff), "normalization": outcome,
             "projection": projection, "matches_expected": True}
            for name, (diff, outcome, projection) in kasa_view.EXPECTED.items()]
    return {"schema_version": 1, "consumer": "kasa-energy", "version": "0.13.0",
            "status": "pass", "cases": rows,
            "summary": {"cases": 12, "matched": 12, "normalized": 9, "invalid": 2,
                        "conversion_errors": 1, "projection_rejected": 3,
                        "projection_filtered": 0, "projection_not_run": 3}}


class EnergyViewTests(unittest.TestCase):
    def test_standalone_and_mixed(self):
        output = render(report())
        self.assertIn("<h1 id=\"overview-title\">Kasa energy compatibility</h1>", output)
        self.assertEqual(output.count('class="state pass">MATCH'), 12)
        self.assertIn("1</strong><span>Conversion Errors", output)
        self.assertNotIn("<script", output)
        combined = render_many([climate_report(), cosa_report(), report()])
        self.assertIn("30</strong><span>Passed", combined)
        self.assertIn('href="#run-3">Run 3 · Kasa energy compatibility', combined)

    def test_invalid_outcome_cannot_project(self):
        data = report()
        data["cases"][6]["projection"] = "accept"
        data["cases"][6]["matches_expected"] = False
        with self.assertRaises(ValueError):
            render(data)

    def test_normalized_outcome_requires_projection(self):
        data = report()
        data["cases"][0]["projection"] = "not-run"
        data["cases"][0]["matches_expected"] = False
        with self.assertRaises(ValueError):
            render(data)

    def test_false_match_rejected(self):
        data = report()
        data["cases"][0]["differences"] = {"dictionary_item_added": 1}
        with self.assertRaises(ValueError):
            render(data)

    def test_summary_and_identity_validation(self):
        for update in ({"consumer": "unknown"}, {"consumer": []}, {"version": "0.14"},
                       {"schema_version": True}, {"status": "fail"}):
            with self.subTest(update=update), self.assertRaises(ValueError):
                render({**report(), **update})
        for field in ("normalized", "conversion_errors", "projection_not_run"):
            data = report()
            data["summary"][field] = True
            with self.assertRaises(ValueError):
                render(data)

    def test_valid_failed_observation(self):
        data = report()
        data["cases"][0]["matches_expected"] = False
        data["summary"]["matched"] = 11
        data["status"] = "fail"
        self.assertIn('class="state fail">MISMATCH', render(data))

    def test_missing_reordered_and_unbounded_counts(self):
        for change in ("missing", "reorder", "limit"):
            data = report()
            if change == "missing":
                data["cases"].pop()
            elif change == "reorder":
                data["cases"].reverse()
            else:
                data["cases"][0]["differences"] = {"values_changed": 10001}
            with self.subTest(change=change), self.assertRaises(ValueError):
                render(data)
