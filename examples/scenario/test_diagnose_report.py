"""Regression tests for the fixed synthetic diagnostic, not acceptance parsing."""
import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import sys
import unittest
from unittest.mock import patch

from examples.scenario import diagnose_report as diagnostic


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "report.xml"

    def inspect(self, raw, code=1):
        self.path.write_bytes(raw)
        return diagnostic.inspect_report(self.path, code, 1)

    def test_duplicate_identity_and_error_categories_without_raw_values(self):
        data = self.inspect(
            b'<testsuites><testsuite>'
            b'<testcase classname="PRIVATE_MARKER" name="PRIVATE_MARKER">'
            b'<failure>AssertionError PRIVATE_MARKER</failure></testcase>'
            b'<testcase classname="PRIVATE_MARKER" name="PRIVATE_MARKER">'
            b'<error message="NotImplementedError">AF_UNIX PRIVATE_MARKER</error>'
            b'</testcase></testsuite></testsuites>')
        self.assertEqual(data["cases"], 2)
        self.assertEqual(data["unique_case_identities"], 1)
        self.assertEqual((data["errors"], data["failures"], data["skipped"]), (1, 1, 0))
        self.assertEqual(set(data["categories"]), {"AssertionError", "NotImplementedError", "AF_UNIX"})
        self.assertNotIn("PRIVATE_MARKER", json.dumps(data))

    def test_invalid_reports_are_distinguished(self):
        self.assertEqual(diagnostic.inspect_report(self.path, 1, 1)["report"], "unreadable")
        for raw, expected in (
            (b"<broken", "malformed"),
            (b"<!DOCTYPE x><testsuite/>", "doctype-rejected"),
            (b"<unknown/>", "unexpected-root"),
            ("<!DOCTYPE testsuite><testsuite/>".encode("utf-16"), "invalid-encoding"),
            ("<testsuite/>".encode("utf-16-le"), "invalid-encoding"),
        ):
            with self.subTest(expected=expected):
                self.assertEqual(self.inspect(raw)["report"], expected)
        with patch.object(diagnostic.run_lab, "MAX_REPORT", 8):
            self.assertEqual(self.inspect(b"<testsuite/>")["report"], "oversized")

    def test_clean_and_skipped_are_observed_not_reclassified(self):
        for body, skipped in ((b"", 0), (b"<skipped/>", 1)):
            with self.subTest(skipped=skipped):
                data = self.inspect(b"<testsuite><testcase>" + body + b"</testcase></testsuite>", 0)
                self.assertEqual(data["exit_code"], 0)
                self.assertEqual(data["cases"], 1)
                self.assertEqual(data["skipped"], skipped)
                self.assertEqual(data["categories"], [])

    def test_diagnostic_does_not_override_acceptance_status(self):
        original = diagnostic.run_lab.test_result
        original_command = diagnostic.run_lab.run_command
        for status, code in (("pass", 0), ("fail", 1), ("error", 2)):
            with self.subTest(status=status), patch.object(
                diagnostic.run_lab, "execute", return_value={"status": status}
            ) as execute, redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(diagnostic.main(), code)
                execute.assert_called_once_with("climate-recovery")
                self.assertEqual(json.loads(stdout.getvalue())["scenario"]["status"], status)
                self.assertIs(diagnostic.run_lab.test_result, original)
                self.assertIs(diagnostic.run_lab.run_command, original_command)


    def test_frozen_scenario_and_clone_categories(self):
        def execute(scenario):
            self.assertEqual(scenario, "climate-frozen")
            def child(args, cwd, env, output, timeout, **kw):
                output.write(b"fatal: RPC failed PRIVATE_MARKER")
                return 128
            with patch.object(diagnostic.run_all, "command", side_effect=child):
                code = diagnostic.run_lab.run_command(["git", "clone", "PRIVATE_URL"],
                                                       self.path.parent, 10)
                self.assertEqual(code, 128)
            return {"status": "error"}
        with patch.object(diagnostic.run_lab, "execute", side_effect=execute), redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(diagnostic.main(["--scenario", "climate-frozen"]), 2)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["commands"][0]["kind"], "upstream-clone")
        self.assertEqual(result["commands"][0]["categories"], ["RPC failed"])
        self.assertNotIn("PRIVATE_MARKER", stdout.getvalue())
        self.assertNotIn("PRIVATE_URL", stdout.getvalue())

    def test_bounded_merged_child_output(self):
        out = io.BytesIO()
        code = diagnostic.run_all.command(
            [sys.executable, "-c", "import sys; print('ok'); print('error', file=sys.stderr)"],
            self.path.parent, None, out, 10, merge_stderr=True)
        self.assertEqual(code, 0)
        self.assertIn(b"ok", out.getvalue())
        self.assertIn(b"error", out.getvalue())

    def test_ha_first_command_is_classified_as_pytest(self):
        def execute(_scenario):
            def child(args, cwd, env, output, timeout, **kw):
                output.write(b"RuntimeError: alias_httpx PRIVATE_MARKER")
                return 1
            with patch.object(diagnostic.run_all, "command", side_effect=child):
                diagnostic.run_lab.run_command(
                    [sys.executable, "-c",
                     "import homeassistant; import pytest; raise SystemExit(pytest.main())"],
                    self.path.parent, 10)
            return {"status": "error"}
        with patch.object(diagnostic.run_lab, "execute", side_effect=execute), redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(diagnostic.main(), 2)
        report = json.loads(stdout.getvalue())
        self.assertEqual(report["commands"][0]["kind"], "pytest")
        self.assertEqual(report["commands"][0]["categories"], ["RuntimeError", "alias_httpx"])
        self.assertNotIn("PRIVATE_MARKER", stdout.getvalue())

    def test_capture_outputs_only_fixed_categories(self):
        def execute(_scenario):
            def child(args, cwd, env, output, timeout, **kw):
                self.assertTrue(kw["merge_stderr"])
                output.write(b"Detected non stopped instances PRIVATE_MARKER")
                return 1
            with patch.object(diagnostic.run_all, "command", side_effect=child):
                code = diagnostic.run_lab.run_command([sys.executable, "-m", "pytest"],
                                                      self.path.parent, 10)
                self.assertEqual(code, 1)
            return {"status": "error"}
        with patch.object(diagnostic.run_lab, "execute", side_effect=execute), redirect_stdout(io.StringIO()) as stdout:
            self.assertEqual(diagnostic.main(), 2)
        result = json.loads(stdout.getvalue())
        self.assertEqual(result["commands"][0]["categories"], ["Detected non stopped instances"])
        self.assertNotIn("PRIVATE_MARKER", stdout.getvalue())


if __name__ == "__main__":
    unittest.main()
