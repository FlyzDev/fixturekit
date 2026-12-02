from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from render_report import validate, render, render_many, read_report, MAX_BYTES, MAX_REPORTS


def report():
    return {
        "schema_version": 1, "scenario": "climate-recovery", "status": "pass",
        "stages": [
            {"name": "environment", "status": "pass"},
            {"name": "contract", "status": "pass", "tests": 5,
             "passed": 5, "failed": 0, "skipped": 0},
            {"name": "upstream", "status": "pass"},
            {"name": "integration", "status": "pass", "tests": 1,
             "passed": 1, "failed": 0, "skipped": 0},
        ],
    }


class StudioTests(unittest.TestCase):
    def test_pass_report(self):
        output = render(report())
        self.assertIn("6</strong><span>Passed", output)
        self.assertIn('class="state pass">PASS', output)
        self.assertIn("Content-Security-Policy", output)
        self.assertNotIn("<script", output)
        self.assertNotIn("https://", output)

    def test_frozen_report(self):
        data = {**report(), "scenario": "climate-frozen"}
        self.assertIn("<h1 id=\"overview-title\">Frozen sensor recovery</h1>", render(data))

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(ValueError):
            validate({**report(), "scenario": "unknown"})

    def test_multi_report_totals_and_navigation(self):
        frozen = {**report(), "scenario": "climate-frozen"}
        output = render_many([report(), frozen])
        self.assertIn("<h1 id=\"overview-title\">Scenario reports</h1>", output)
        self.assertIn("12</strong><span>Passed", output)
        self.assertIn('href="#run-1"', output)
        self.assertIn('href="#run-2"', output)
        self.assertIn('id="run-1"', output)
        self.assertIn('id="run-2"', output)
        self.assertIn("2 supplied reports · 2 passed", output)

    def test_mixed_outcomes(self):
        failed = report()
        failed["status"] = "fail"
        failed["stages"][-1].update(status="fail", passed=0, failed=1)
        errored = {**report(), "status": "error", "stages": [
            {"name": "environment", "status": "error", "reason": "stage-execution-failed"}]}
        output = render_many([report(), failed, errored])
        self.assertIn('<h1 id="overview-title">Scenario reports</h1><span class="state error">ERROR', output)
        self.assertIn("3 supplied reports · 1 passed · 1 failed · 1 errors", output)
        self.assertIn("11</strong><span>Passed", output)
        self.assertIn("1</strong><span>Failed", output)
        self.assertIn('<h1 id="overview-title">Scenario reports</h1><span class="state fail">FAIL',
                      render_many([report(), failed]))

    def test_repeated_runs_count_separately(self):
        output = render_many([report(), report()])
        self.assertIn("12</strong><span>Passed", output)
        self.assertIn("Run 2 · Climate recovery", output)

    def test_collection_bounds_and_invalid_member(self):
        for reports in ([], [report()] * (MAX_REPORTS + 1), [report(), {}]):
            with self.subTest(size=len(reports)), self.assertRaises(ValueError):
                render_many(reports)

    def test_failure_and_not_run(self):
        data = report()
        data["status"] = "fail"
        data["stages"] = data["stages"][:2]
        data["stages"][1].update(status="fail", passed=4, failed=1)
        output = render(data)
        self.assertIn('class="state fail">FAIL', output)
        self.assertEqual(output.count('class="state not-run"'), 2)

    def test_error_report(self):
        data = report()
        data["status"] = "error"
        data["stages"] = [{"name": "environment", "status": "error",
                           "reason": "stage-execution-failed"}]
        self.assertIn("stage execution failed", render(data))

    def test_skipped_is_not_pass(self):
        data = report()
        data["stages"][1].update(passed=4, skipped=1)
        with self.assertRaises(ValueError):
            validate(data)

    def test_reject_incomplete_pass(self):
        data = report()
        data["stages"].pop()
        with self.assertRaises(ValueError):
            validate(data)

    def test_reject_wrong_order(self):
        data = report()
        data["stages"][0], data["stages"][1] = data["stages"][1], data["stages"][0]
        with self.assertRaises(ValueError):
            validate(data)

    def test_reject_inconsistent_counts_and_booleans(self):
        for counts in ({"passed": 6}, {"passed": True}, {"tests": 4}):
            with self.subTest(counts=counts):
                data = report()
                data["stages"][1].update(counts)
                with self.assertRaises(ValueError):
                    validate(data)

    def test_reject_version_and_status_mismatch(self):
        for change in ({"schema_version": True}, {"schema_version": 2}, {"status": "fail"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                validate({**report(), **change})

    def test_reject_unknown_field_or_stage_text(self):
        data = report()
        data["stages"][0]["extra"] = "<script>demo</script>"
        with self.assertRaises(ValueError):
            render(data)
        data = report()
        data["stages"][0]["name"] = "<script>demo</script>"
        with self.assertRaises(ValueError):
            render(data)

    def test_bounded_json_and_duplicates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "report.json"
            path.write_text(json.dumps(report()))
            self.assertEqual(read_report(path), report())
            for raw in ('{"status":"pass","status":"fail"}', "x" * (MAX_BYTES + 1), "{"):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    read_report(path)

    def test_render_does_not_mutate(self):
        data = report()
        original = deepcopy(data)
        render(data)
        self.assertEqual(data, original)


if __name__ == "__main__":
    unittest.main()
