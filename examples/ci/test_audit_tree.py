"""Consumer helper tests against the installed package."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET
from unittest.mock import patch

import audit_tree


class TreeTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def run_tree(self, *args):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = audit_tree.main([str(self.root), *args])
        return code, [json.loads(line) for line in output.getvalue().splitlines()]

    def test_stable_order_and_error_precedence(self):
        (self.root / "z.json").write_text("{}")
        (self.root / "a.json").write_text("{")
        (self.root / "middle.json").write_text('{"category":"cz","product_id":"Demo","status":{}}')
        code, rows = self.run_tree("--profile", "tuya")
        self.assertEqual(code, 2)
        self.assertEqual(rows[0], {"file_index": 1, "error": "unreadable-or-invalid"})
        self.assertEqual(rows[1], {"file_index": 2, "findings": []})
        self.assertEqual(rows[2]["findings"][0]["rule"], "tuya-shape")

    def test_local_index_matches_audit(self):
        (self.root / "z.json").write_text("{")
        (self.root / "a.json").write_text("{}")
        code, rows = self.run_tree()
        self.assertEqual(code, 2)
        self.assertNotIn("relative_path", rows[0])
        self.assertEqual(rows[1]["file_index"], 2)
        code, index = self.run_tree("--list-only")
        self.assertEqual(code, 0)
        self.assertEqual(index, [{"file_index": 1, "relative_path": "a.json"},
                                 {"file_index": 2, "relative_path": "z.json"}])

    def test_list_mode_still_rejects_empty_selection(self):
        self.assertEqual(self.run_tree("--list-only"),
                         (2, [{"error": "invalid-or-empty-fixture-tree"}]))

    def test_summary_mixed_outcomes(self):
        (self.root / "a.json").write_text("{")
        (self.root / "b.json").write_text('{"category":"cz","product_id":"Demo","status":{}}')
        (self.root / "c.json").write_text("{}")
        code, rows = self.run_tree("--profile", "tuya", "--summary")
        self.assertEqual(code, 2)
        self.assertEqual(rows, [{"schema_version": 1, "profile": "tuya",
                                 "status": "error", "files": 3, "clean": 1,
                                 "with_findings": 1, "invalid": 1,
                                 "files_by_rule": {"tuya-shape": 1}}])

    def test_summary_pass_and_fail(self):
        path = self.root / "a.json"
        path.write_text('{"category":"cz","product_id":"Demo","status":{}}')
        code, rows = self.run_tree("--profile", "tuya", "--summary")
        self.assertEqual((code, rows[0]["status"], rows[0]["clean"]), (0, "pass", 1))
        path.write_text("{}")
        code, rows = self.run_tree("--profile", "tuya", "--summary")
        self.assertEqual((code, rows[0]["status"], rows[0]["with_findings"]), (1, "fail", 1))

    def test_summary_rule_counts_are_per_file(self):
        from iot_fixturekit.audit import Finding
        for name in ("a.json", "b.json"):
            (self.root / name).write_text("{}")
        with patch.object(audit_tree, "audit_file",
                          return_value=[Finding("demo-rule", 1), Finding("demo-rule", 2)]):
            code, rows = self.run_tree("--summary")
        self.assertEqual(code, 1)
        self.assertEqual(rows[0]["files_by_rule"], {"demo-rule": 2})

    def test_summary_selection_error_is_not_clean(self):
        code, rows = self.run_tree("--summary")
        self.assertEqual(code, 2)
        self.assertEqual(rows, [{"schema_version": 1, "profile": "generic",
                                 "status": "error", "error": "invalid-or-empty-fixture-tree"}])

    def test_github_summary_preserves_failure_and_existing_text(self):
        target = self.root / "summary.md"
        target.write_text("Previous section\n")
        (self.root / "a.json").write_text("{}")
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(target)}):
            code, rows = self.run_tree("--profile", "tuya", "--summary", "--github-summary")
        self.assertEqual(code, 1)
        self.assertEqual(rows[0]["status"], "fail")
        text = target.read_text()
        self.assertTrue(text.startswith("Previous section\n"))
        self.assertIn("| With findings | 1 |", text)
        self.assertNotIn("a.json", text)

    def test_github_summary_invalid_selection(self):
        target = self.root / "summary.md"
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(target)}):
            code, rows = self.run_tree("--summary", "--github-summary")
        self.assertEqual(code, 2)
        self.assertEqual(rows[0]["status"], "error")
        self.assertIn("Fixture selection invalid or empty.", target.read_text())

    def test_github_summary_write_failure_is_error(self):
        (self.root / "a.json").write_text("{}")
        stderr = io.StringIO()
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}), contextlib.redirect_stderr(stderr):
            code, rows = self.run_tree("--summary", "--github-summary")
        self.assertEqual(code, 2)
        self.assertEqual(rows[0]["status"], "pass")
        self.assertEqual(json.loads(stderr.getvalue()), {"error": "github-summary-write-failed"})

    def test_github_summary_requires_summary_mode(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            audit_tree.main([str(self.root), "--github-summary"])
        self.assertEqual(error.exception.code, 2)

    def test_junit_mixed_results(self):
        (self.root / "a.json").write_text("{")
        (self.root / "b.json").write_text('{"category":"cz","product_id":"Demo","status":{}}')
        (self.root / "c.json").write_text("{}")
        target = self.root / "report.xml"
        code, rows = self.run_tree("--profile", "tuya", "--summary", "--junit", str(target))
        self.assertEqual(code, 2)
        suite = ET.parse(target).getroot()
        self.assertEqual((suite.get("tests"), suite.get("failures"), suite.get("errors")), ("3", "1", "1"))
        cases = suite.findall("testcase")
        self.assertEqual([case.get("name") for case in cases], ["fixture-1", "fixture-2", "fixture-3"])
        self.assertIsNotNone(cases[0].find("error"))
        self.assertEqual(len(cases[1]), 0)
        self.assertEqual(cases[2].find("failure").text, "tuya-shape")
        self.assertNotIn("a.json", target.read_text())
        self.assertNotIn(str(self.root), target.read_text())

    def test_junit_selection_failure_has_error_case(self):
        target = self.root / "report.xml"
        code, rows = self.run_tree("--summary", "--junit", str(target))
        self.assertEqual(code, 2)
        suite = ET.parse(target).getroot()
        self.assertEqual((suite.get("tests"), suite.get("errors")), ("1", "1"))

    def test_junit_never_overwrites(self):
        (self.root / "a.json").write_text("{}")
        target = self.root / "report.xml"
        target.write_text("preserve")
        stderr = io.StringIO()
        with contextlib.redirect_stderr(stderr):
            code, rows = self.run_tree("--summary", "--junit", str(target))
        self.assertEqual(code, 2)
        self.assertEqual(target.read_text(), "preserve")
        self.assertEqual(json.loads(stderr.getvalue()), {"error": "junit-write-failed"})

    def test_junit_requires_summary(self):
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
            audit_tree.main([str(self.root), "--junit", str(self.root / "report.xml")])
        self.assertEqual(error.exception.code, 2)

    def test_reviewed_placeholder_policy_matches_all_reports(self):
        fixtures = self.root / "fixtures"
        fixtures.mkdir()
        sample = fixtures / "a.json"
        sample.write_text('{"wifi":{"mac":"02:00:00:00:00:01"}}')
        policy = self.root / "policy.json"
        policy.write_text(json.dumps({"version": 1, "placeholders": [
            {"path": ["wifi", "mac"], "rule": "mac", "value": "02:00:00:00:00:01"}]}))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = audit_tree.main([str(fixtures), "--policy", str(policy)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["findings"], [])
        target = self.root / "report.xml"
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = audit_tree.main([str(fixtures), "--policy", str(policy), "--summary", "--junit", str(target)])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["clean"], 1)
        self.assertEqual(ET.parse(target).getroot().get("failures"), "0")

    def test_invalid_policy_stops_before_selection(self):
        policy = self.root / "bad.json"
        policy.write_text('{"version":2,"placeholders":[]}')
        with patch.object(audit_tree, "collect") as collect:
            code, rows = self.run_tree("--policy", str(policy), "--summary")
        collect.assert_not_called()
        self.assertEqual(code, 2)
        self.assertEqual(rows[0]["error"], "invalid-placeholder-policy")

    def test_policy_inside_tree_is_rejected(self):
        policy = self.root / "policy.json"
        policy.write_text('{"version":1,"placeholders":[]}')
        self.assertEqual(self.run_tree("--policy", str(policy))[0], 2)

    def test_policy_rejected_for_xml_and_listing(self):
        for args in (["--profile", "plugwise"], ["--list-only"]):
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as error:
                audit_tree.main([str(self.root), "--policy", "policy.json", *args])
            self.assertEqual(error.exception.code, 2)

    def test_empty_selection(self):
        (self.root / "readme.txt").touch()
        self.assertEqual(self.run_tree(), (2, [{"error": "invalid-or-empty-fixture-tree"}]))

    def test_nested_files_and_case(self):
        folder = self.root / "nested"
        folder.mkdir()
        (folder / "demo.JSON").write_text("{}")
        self.assertEqual(self.run_tree(), (0, [{"file_index": 1, "findings": []}]))

    def test_xml_profile(self):
        (self.root / "demo.xml").write_text("<root/>")
        (self.root / "ignored.json").write_text("{")
        self.assertEqual(self.run_tree("--profile", "plugwise"), (0, [{"file_index": 1, "findings": []}]))

    def test_selection_limit(self):
        (self.root / "a.json").write_text("{}")
        (self.root / "b.json").write_text("{}")
        with patch.object(audit_tree, "MAX_FILES", 1):
            self.assertEqual(self.run_tree()[0], 2)

    def test_linked_candidate_rejected(self):
        target = self.root / "target.txt"
        target.write_text("{}")
        try:
            (self.root / "alias.json").symlink_to(target)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        self.assertEqual(self.run_tree()[0], 2)


if __name__ == "__main__":
    unittest.main()
