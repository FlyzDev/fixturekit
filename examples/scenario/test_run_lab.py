from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

import run_lab


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.report = Path(self.temp.name) / "report.xml"

    def result(self, content, code=0, expected=1):
        self.report.write_text(content)
        return run_lab.test_result(self.report, code, expected)

    def test_pass(self):
        self.assertEqual(self.result("<testsuites><testsuite><testcase/></testsuite></testsuites>"),
                         {"status": "pass", "tests": 1, "passed": 1, "failed": 0, "skipped": 0})

    def test_failure(self):
        result = self.result("<testsuite><testcase><failure/></testcase></testsuite>", 1)
        self.assertEqual((result["status"], result["failed"]), ("fail", 1))

    def test_skip_is_not_success(self):
        result = self.result("<testsuite><testcase><skipped/></testcase></testsuite>")
        self.assertEqual((result["status"], result["skipped"]), ("fail", 1))

    def test_wrong_count_rejected(self):
        self.assertEqual(self.result("<testsuite/>")["status"], "error")

    def test_bad_xml_and_doctype_rejected(self):
        for xml in ("<broken", "<!DOCTYPE x><testsuite><testcase/></testsuite>"):
            with self.subTest(xml=xml):
                self.assertEqual(self.result(xml)["status"], "error")

    def test_non_utf8_reports_rejected_before_xml_parsing(self):
        for encoding in ("utf-16", "utf-16-le", "utf-16-be", "utf-32"):
            with self.subTest(encoding=encoding):
                self.report.write_bytes(
                    "<!DOCTYPE testsuite><testsuite><testcase/></testsuite>".encode(encoding))
                self.assertEqual(run_lab.test_result(self.report, 0, 1)["status"], "error")

    def test_utf8_report_with_bom_and_declaration(self):
        self.report.write_bytes(
            '<?xml version="1.0" encoding="UTF-8"?><testsuite><testcase/></testsuite>'.encode("utf-8-sig"))
        self.assertEqual(run_lab.test_result(self.report, 0, 1)["status"], "pass")

    def test_nonzero_runner_status_not_success(self):
        xml = "<testsuite><testcase/></testsuite>"
        self.assertEqual(self.result(xml, 1)["status"], "fail")
        self.assertEqual(self.result(xml, 2)["status"], "error")

    def test_missing_or_oversized_report(self):
        self.assertEqual(run_lab.test_result(self.report, 0, 1)["status"], "error")
        with patch.object(run_lab, "MAX_REPORT", 16):
            self.assertEqual(self.result("<testsuite><testcase/></testsuite>")["status"], "error")

    def test_unknown_scenario_rejected(self):
        with self.assertRaises(ValueError):
            run_lab.execute("unknown")

    def test_frozen_environment_error_preserves_scenario(self):
        with patch.object(run_lab, "version", return_value="unexpected"):
            result = run_lab.execute("climate-frozen")
        self.assertEqual((result["scenario"], result["status"]), ("climate-frozen", "error"))

    def test_shared_adapter_copied_with_each_scenario(self):
        for scenario in run_lab.CATALOG:
            with self.subTest(scenario=scenario):
                root = Path(self.temp.name) / scenario
                (root / "tests").mkdir(parents=True)
                target = run_lab.prepare_scenario(root, scenario)
                self.assertEqual({f.name for f in target.iterdir()},
                                 {"__init__.py", "scenario_contract.py", scenario + ".json",
                                  "test_combined_scenario.py", "compare.py"})
                self.assertEqual((target / "compare.py").read_bytes(),
                                 (run_lab.HERE.parent / "diff" / "compare.py").read_bytes())

    def test_prepare_rejects_unknown_scenario_before_writing(self):
        root = Path(self.temp.name)
        with self.assertRaises(ValueError):
            run_lab.prepare_scenario(root, "unknown")
        self.assertFalse((root / "tests").exists())

    def test_environment_mismatch_fails_before_clone(self):
        with patch.object(run_lab, "version", return_value="unexpected"), \
             patch.object(run_lab, "run_command") as command:
            result = run_lab.execute()
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["stages"][0]["name"], "environment")
        command.assert_not_called()


    def test_fixed_pytest_environment_for_both_stages(self):
        overrides = {"PYTEST_ADDOPTS": "--collect-only",
                     "PYTEST_PLUGINS": "unwanted.plugin",
                     "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
                     "pytest_addopts": "--maxfail=1",
                     "PATH": "trusted"}
        with patch.dict(os.environ, overrides, clear=True):
            original = dict(os.environ)
            for contract in (True, False):
                with self.subTest(contract=contract), \
                        patch.object(run_lab, "run_command", return_value=0) as command, \
                        patch.object(run_lab, "test_result", return_value={"status": "pass"}):
                    run_lab.run_tests(self.report.parent, "fixed.py", self.report, 1,
                                      contract=contract)
                    args, cwd, timeout, env = command.call_args.args
                    self.assertIn("fixed.py", args)
                    self.assertNotIn("--collect-only", args)
                    self.assertEqual(cwd, self.report.parent)
                    self.assertEqual(timeout, 90)
                    self.assertNotIn("PYTEST_ADDOPTS", env)
                    self.assertNotIn("pytest_addopts", env)
                    self.assertNotIn("PYTEST_PLUGINS", env)
                    self.assertEqual(env.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD"),
                                     "1")
                    if not contract:
                        self.assertEqual(args[1], "-c")
                        self.assertTrue(args[2].startswith("import homeassistant; import pytest;"))
                        self.assertEqual([args[i+1] for i, a in enumerate(args) if a == "-p"],
                                         ["pytest_homeassistant.bootstrap", "pytest_asyncio.plugin", "pytest_socket", "pytest_freezer"])
                    self.assertEqual(env["PATH"], "trusted")
                    self.assertEqual(dict(os.environ), original)


class HarnessMigrationTests(unittest.TestCase):
    def test_verified_import_only_and_no_partial_preflight(self):
        import hashlib
        import migrate_harness as migration
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            paths = [root / "a.py", root / "b.py"]
            original = b"from pytest_homeassistant_custom_component.common import MockConfigEntry\n"
            for path in paths:
                path.write_bytes(original)
            files = {p.name: hashlib.sha256(original).hexdigest() for p in paths}
            rev = type("Result", (), {"stdout": migration.REVISION + "\n"})()
            with patch.object(migration, "FILES", files), \
                 patch.object(migration.subprocess, "run", return_value=rev):
                paths[1].write_bytes(original + b"# unexpected")
                with self.assertRaises(ValueError):
                    migration.migrate(root)
                self.assertEqual(paths[0].read_bytes(), original)
                paths[1].write_bytes(original)
                migration.migrate(root)
                for path in paths:
                    self.assertEqual(path.read_bytes(),
                                     original.replace(migration.OLD, migration.NEW))
                with self.assertRaises(ValueError):
                    migration.migrate(root)

    def test_wrong_revision_rejected(self):
        import migrate_harness as migration
        rev = type("Result", (), {"stdout": "unexpected\n"})()
        with patch.object(migration.subprocess, "run", return_value=rev):
            with self.assertRaisesRegex(ValueError, "unexpected upstream revision"):
                migration.migrate(Path("."))


if __name__ == "__main__":
    unittest.main()
