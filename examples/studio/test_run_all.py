"""Orchestration checks without installing dependencies or contacting devices."""
import json
import io
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from examples.studio import run_all
from test_render_report import report as climate_report
from test_compatibility_view import report as cosa_report
from test_kasa_view import report as kasa_report


class UnifiedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.target = self.root / "run"

    def report(self, name, scratch):
        if name == "cosa":
            return cosa_report()
        if name == "kasa-energy":
            return kasa_report()
        return {**climate_report(), "scenario": name}

    def test_fixed_execution_order_and_collection(self):
        with patch.object(run_all, "execute", side_effect=self.report) as execute:
            result = run_all.run("all", self.target)
        self.assertEqual([call.args[0] for call in execute.call_args_list], list(run_all.SCOPES["all"]))
        self.assertTrue(result["collection_complete"])
        self.assertEqual(result["status"], "pass")
        manifest = json.loads((self.target / "collection/manifest.json").read_text())
        self.assertEqual(manifest["totals"]["passed"], 36)

    def test_incomplete_child_does_not_hide_other_reports(self):
        def execute(name, scratch):
            if name == "cosa":
                raise subprocess.TimeoutExpired("fixed", 360)
            return self.report(name, scratch)
        with patch.object(run_all, "execute", side_effect=execute):
            result = run_all.run("all", self.target)
        self.assertEqual(result["status"], "error")
        self.assertFalse(result["collection_complete"])
        self.assertFalse((self.target / "collection").exists())
        self.assertEqual(len(list((self.target / "reports").glob("*.json"))), 3)
        self.assertEqual(result["results"][2], {"id": "cosa", "status": "error", "report": False, "reason": "child-timeout"})

    def test_existing_output_prevents_execution(self):
        self.target.mkdir()
        with patch.object(run_all, "execute") as execute, self.assertRaises(FileExistsError):
            run_all.run("all", self.target)
        execute.assert_not_called()

    def test_fixed_scope_and_environment(self):
        with patch.dict(run_all.os.environ, {"PYTHONPATH": "unwanted", "VIRTUAL_ENV": "unwanted"}):
            self.assertNotIn("PYTHONPATH", run_all.environment())
            self.assertNotIn("VIRTUAL_ENV", run_all.environment())
        self.assertIn("3.14", run_all.invocation("climate-frozen"))
        self.assertIn("homeassistant==2025.12.5", run_all.invocation("cosa"))
        self.assertIn("python-kasa==0.13.0", run_all.invocation("kasa-energy"))
        with self.assertRaises(ValueError):
            run_all.invocation("unknown")

    def test_child_exit_and_identity_must_match(self):
        for code, name in ((1, "climate-recovery"), (0, "climate-frozen")):
            with self.subTest(code=code, name=name), tempfile.TemporaryDirectory() as tmp:
                def command(args, cwd, env, stdout, timeout):
                    stdout.write(json.dumps(climate_report()).encode())
                    return code
                with patch.object(run_all, "command", side_effect=command), self.assertRaises(ValueError):
                    run_all.execute(name, Path(tmp))

    def test_valid_failed_report_retained(self):
        def execute(name, scratch):
            report = self.report(name, scratch)
            if name == "cosa":
                report["cases"][0]["matches_expected"] = False
                report["summary"]["matched"] = 11
                report["status"] = "fail"
            return report
        with patch.object(run_all, "execute", side_effect=execute):
            result = run_all.run("consumers", self.target)
        self.assertTrue(result["collection_complete"])
        self.assertEqual(result["status"], "fail")
        self.assertEqual(json.loads((self.target / "collection/manifest.json").read_text())["totals"]["failed"], 1)

    def test_check_does_not_execute_or_create_output(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "run") as run, redirect_stdout(io.StringIO()) as out:
            self.assertEqual(run_all.main(["--check"]), 0)
        run.assert_not_called()
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertFalse(self.target.exists())

    def test_missing_tool_before_execution(self):
        with patch.object(run_all.shutil, "which", return_value=None), \
                patch.object(run_all, "run") as run, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--output-dir", str(self.target)]), 2)
        run.assert_not_called()
        self.assertIn("Missing prerequisites: git, uv", err.getvalue())
        self.assertFalse(self.target.exists())

    def test_progress_does_not_contaminate_json_stdout(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute", side_effect=self.report), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--scope", "consumers", "--output-dir", str(self.target)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertIn("[1/2] cosa: starting", err.getvalue())
        self.assertIn("Collecting validated reports", err.getvalue())

    def test_quiet_suppresses_progress(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute", side_effect=self.report), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--quiet", "--scope", "consumers", "--output-dir", str(self.target)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertEqual(err.getvalue(), "")

    def test_invalid_child_report_has_fixed_reason(self):
        def command(args, cwd, env, stdout, timeout):
            stdout.write(b"not-json")
            return 2
        with patch.object(run_all, "command", side_effect=command):
            with self.assertRaisesRegex(run_all.ExecutionError, "^missing-or-invalid-report$"):
                run_all.execute("kasa-energy", self.root)
