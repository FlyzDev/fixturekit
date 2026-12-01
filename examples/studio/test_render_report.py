from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from render_report import validate, render, read_report, MAX_BYTES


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
        self.assertIn("<h1>Frozen sensor recovery</h1>", render(data))

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(ValueError):
            validate({**report(), "scenario": "unknown"})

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
