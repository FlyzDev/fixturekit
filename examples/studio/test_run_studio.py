import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.studio import run_studio
from test_render_report import report


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.target = Path(self.temp.name) / "results"

    def test_catalog_matches_supported_reports(self):
        from examples.studio.render_report import SCENARIOS
        self.assertEqual(set(run_studio.CATALOG), set(SCENARIOS))

    def test_collection_success(self):
        with patch.object(run_studio, "execute", side_effect=lambda name: {**report(), "scenario": name}) as execute:
            result = run_studio.run_collection(list(run_studio.CATALOG), self.target)
        self.assertEqual(execute.call_count, 2)
        self.assertEqual(result, {"status": "pass", "reports": 2, "dashboard": "dashboard.html"})
        self.assertEqual(len(list(self.target.glob("*.json"))), 2)
        self.assertIn("12</strong><span>Passed", (self.target / "dashboard.html").read_text())

    def test_failure_does_not_prevent_second_run(self):
        failed = report()
        failed["status"] = "fail"
        failed["stages"][-1].update(status="fail", passed=0, failed=1)
        error = {"schema_version": 1, "scenario": "climate-frozen", "status": "error",
                 "stages": [{"name": "environment", "status": "error", "reason": "stage-execution-failed"}]}
        with patch.object(run_studio, "execute", side_effect=[failed, error]) as execute:
            result = run_studio.run_collection(list(run_studio.CATALOG), self.target)
        self.assertEqual(execute.call_count, 2)
        self.assertEqual(result["status"], "error")
        self.assertTrue((self.target / "dashboard.html").exists())

    def test_existing_directory_preserved(self):
        self.target.mkdir()
        original = self.target / "dashboard.html"
        original.write_text("previous report")
        with patch.object(run_studio, "execute") as execute, self.assertRaises(FileExistsError):
            run_studio.run_collection(["climate-recovery"], self.target)
        execute.assert_not_called()
        self.assertEqual(original.read_text(), "previous report")

    def test_invalid_selection_before_execution(self):
        for selection in ([], ["unknown"], ["climate-frozen", "climate-frozen"]):
            with self.subTest(selection=selection), patch.object(run_studio, "execute") as execute:
                with self.assertRaises(ValueError):
                    run_studio.run_collection(selection, self.target)
                execute.assert_not_called()
                self.assertFalse(self.target.exists())

    def test_wrong_report_rejected(self):
        with patch.object(run_studio, "execute", return_value=report()):
            with self.assertRaises(ValueError):
                run_studio.run_collection(["climate-frozen"], self.target)
        self.assertFalse((self.target / "dashboard.html").exists())


if __name__ == "__main__":
    unittest.main()
