"""Published-package regression tests for configured fixture audit groups."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import shutil
import unittest
from unittest.mock import patch

import audit_groups


class GroupTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.config = self.root / "groups.json"
        self.groups = [
            {"id": "general", "root": "general", "profile": "generic"},
            {"id": "tuya", "root": "tuya", "profile": "tuya"},
            {"id": "xml", "root": "xml", "profile": "plugwise"},
        ]
        for item in self.groups:
            (self.root / item["root"]).mkdir()
        (self.root / "general/a.json").write_text("{}")
        (self.root / "tuya/a.json").write_text('{"category":"cz","product_id":"Demo","status":{}}')
        (self.root / "xml/a.xml").write_text("<root/>")

    def invoke(self):
        self.config.write_text(json.dumps({"schema_version": 1, "groups": self.groups}))
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = audit_groups.main([str(self.config)])
        return code, json.loads(output.getvalue())

    def test_all_profiles_pass(self):
        code, report = self.invoke()
        self.assertEqual(code, 0)
        self.assertEqual(report["totals"], {"files": 3, "clean": 3, "with_findings": 0, "invalid": 0})
        self.assertEqual([row["id"] for row in report["groups"]], ["general", "tuya", "xml"])
        self.assertNotIn(str(self.root), json.dumps(report))

    def test_all_groups_run_despite_failures(self):
        (self.root / "general/a.json").write_text("{")
        (self.root / "tuya/a.json").write_text("{}")
        code, report = self.invoke()
        self.assertEqual(code, 2)
        self.assertEqual([row["status"] for row in report["groups"]], ["error", "fail", "pass"])

    def test_invalid_config_preflight_prevents_partial_audit(self):
        self.groups[-1]["root"] = "../outside"
        with patch.object(audit_groups, "summarize") as scan:
            code, report = self.invoke()
        scan.assert_not_called()
        self.assertEqual(code, 2)
        self.assertEqual(report["error"], "invalid-group-configuration-or-selection")

    def test_duplicate_identity_and_overlapping_roots(self):
        self.groups[1]["id"] = "general"
        self.assertEqual(self.invoke()[0], 2)
        self.groups[1]["id"] = "tuya"
        self.groups[1]["root"] = "general"
        self.assertEqual(self.invoke()[0], 2)

    def test_policy_per_group(self):
        (self.root / "general/a.json").write_text('{"wifi":{"mac":"02:00:00:00:00:01"}}')
        self.assertEqual(self.invoke()[0], 1)
        (self.root / "policy.json").write_text(json.dumps({"version": 1, "placeholders": [
            {"path": ["wifi", "mac"], "rule": "mac", "value": "02:00:00:00:00:01"}]}))
        self.groups[0]["policy"] = "policy.json"
        self.assertEqual(self.invoke()[0], 0)

    def test_total_file_limit(self):
        with patch.object(audit_groups, "MAX_TOTAL_FILES", 2):
            self.assertEqual(self.invoke()[0], 2)

    def test_reject_absolute_path_and_duplicate_group(self):
        self.groups[0]["root"] = str(self.root / "general")
        self.assertEqual(self.invoke()[0], 2)

    def test_policy_selected_as_fixture_is_rejected(self):
        (self.root / "general/policy.json").write_text('{"version":1,"placeholders":[]}')
        self.groups[1]["policy"] = "general/policy.json"
        self.assertEqual(self.invoke()[0], 2)

    def test_linked_root_rejected(self):
        try:
            (self.root / "alias").symlink_to(self.root / "general", target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest("symlink creation unavailable")
        self.groups[0]["root"] = "alias"
        self.assertEqual(self.invoke()[0], 2)

    def test_checked_in_example_and_policy_removal(self):
        source = Path(__file__).resolve().parent / "mixed-fixtures"
        demo = self.root / "demo"
        shutil.copytree(source, demo)
        config = demo / "fixturekit.json"
        code, report = audit_groups.run(config)
        self.assertEqual(code, 0)
        self.assertEqual(report["totals"],
                         {"files": 4, "clean": 4, "with_findings": 0, "invalid": 0})
        self.assertEqual([g["id"] for g in report["groups"]],
                         ["general", "tuya", "plugwise", "shelly"])
        data = json.loads(config.read_text())
        del data["groups"][-1]["policy"]
        config.write_text(json.dumps(data))
        code, report = audit_groups.run(config)
        self.assertEqual(code, 1)
        self.assertEqual(report["groups"][-1]["files_by_rule"], {"mac": 1})
        self.assertEqual(report["totals"]["clean"], 3)

    def test_empty_selection(self):
        (self.root / "general/a.json").unlink()
        self.assertEqual(self.invoke()[0], 2)


if __name__ == "__main__":
    unittest.main()
