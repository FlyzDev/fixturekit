from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from examples.studio import compatibility_view as compat
from examples.studio.render_report import render, render_many, read_report
from test_render_report import report as climate_report


def report():
    rows = [{"case": name, "differences": {category: 1}, "parser": parser,
             "projection": projection, "matches_expected": True}
            for name, (category, parser, projection) in compat.EXPECTED.items()]
    return {"schema_version": 1, "consumer": "cosa", "revision": compat.REVISION,
            "status": "pass", "cases": rows,
            "summary": {"cases": 12, "matched": 12, "parser_rejected": 5,
                        "projection_rejected": 9, "projection_filtered": 1}}


class CompatibilityViewTests(unittest.TestCase):
    def test_render_actual_shape(self):
        output = render(report())
        self.assertIn("<h1 id=\"overview-title\">Cosa compatibility</h1>", output)
        self.assertIn("12</strong><span>Passed", output)
        self.assertIn("5</strong><span>Parser Rejects", output)
        self.assertIn("9</strong><span>Policy Rejects", output)
        self.assertIn("Expected rejection is a successful observation", output)
        self.assertEqual(output.count('class="state pass">MATCH'), 12)
        self.assertNotIn("<script", output)
        self.assertNotIn("https://", output)

    def test_mixed_report_aggregation_and_navigation(self):
        output = render_many([climate_report(), report()])
        self.assertIn("<h1 id=\"overview-title\">Studio reports</h1>", output)
        self.assertIn("18</strong><span>Passed", output)
        self.assertIn('href="#run-2">Run 2 · Cosa compatibility', output)
        self.assertIn('id="run-2"', output)

    def test_normalization_mismatch_can_keep_same_visible_outcomes(self):
        data = report()
        data["cases"][0]["matches_expected"] = False
        data["summary"]["matched"] = 11
        data["status"] = "fail"
        output = render(data)
        self.assertIn('class="state fail">MISMATCH', output)
        self.assertIn("1</strong><span>Failed", output)

    def test_false_success_rejected(self):
        data = report()
        data["cases"][0]["parser"] = "reject"
        data["summary"]["parser_rejected"] = 6
        with self.assertRaises(ValueError):
            render(data)

    def test_missing_duplicate_reordered_cases_rejected(self):
        for change in ("missing", "duplicate", "order"):
            data = report()
            if change == "missing":
                data["cases"].pop()
            elif change == "duplicate":
                data["cases"][1] = deepcopy(data["cases"][0])
            else:
                data["cases"].reverse()
            with self.subTest(change=change), self.assertRaises(ValueError):
                render(data)

    def test_bad_difference_values_rejected(self):
        for diff in ({"unknown": 1}, {"values_changed": True},
                     {"values_changed": 0}, {"values_changed": 10001},
                     {"values_changed": 6000, "type_changes": 6000}):
            data = report()
            data["cases"][0]["differences"] = diff
            with self.subTest(diff=diff), self.assertRaises(ValueError):
                render(data)

    def test_untrusted_fields_rejected(self):
        for field, value in (("consumer", "<script>"), ("revision", "wrong"),
                             ("schema_version", True), ("status", "fail")):
            with self.subTest(field=field), self.assertRaises(ValueError):
                render({**report(), field: value})

    def test_summary_recomputed_and_bool_rejected(self):
        for change in ({"matched": 11}, {"projection_filtered": True}, {"extra": 1}):
            data = report()
            data["summary"].update(change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                render(data)

    def test_read_json_and_no_mutation(self):
        data = report()
        copy = deepcopy(data)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual(read_report(path), data)
            render(data)
            self.assertEqual(data, copy)
