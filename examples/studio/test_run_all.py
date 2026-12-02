"""Orchestration checks without installing dependencies or contacting devices."""
import json
import hashlib
import io
import os
import time
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from examples.studio import run_all
from test_render_report import report as climate_report
from test_compatibility_view import report as cosa_report
from test_kasa_view import report as kasa_report
from test_chaos_view import report as chaos_report


class UnifiedTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.target = self.root / "run"

    def report(self, name, scratch):
        if name == "network-chaos":
            return chaos_report()
        if name in ("kasa-network", "ha-network"):
            from examples.studio.chaos_view import CATALOGS
            return {"schema_version": 1, "scenario": name, "status": "pass",
                    "cases": [{"id": identity, "status": "pass"} for identity in CATALOGS[name]]}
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

    def test_cli_existing_output_recovery_without_path_disclosure(self):
        self.target.mkdir()
        sentinel = self.target / "keep.txt"
        sentinel.write_text("previous")
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute") as execute, \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--ha-direct", "--scope", "consumers", "--output-dir", str(self.target), "--quiet"]), 2)
        execute.assert_not_called()
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Choose a new --output-dir", err.getvalue())
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertEqual(sentinel.read_text(), "previous")

    def test_incomplete_run_cli_points_to_retained_reports_even_when_quiet(self):
        def execute(name, scratch):
            if name == "cosa":
                raise run_all.ExecutionError("child-output-limit")
            return self.report(name, scratch)
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute", side_effect=execute), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--ha-direct", "--scope", "consumers", "--quiet", "--output-dir", str(self.target)]), 2)
        self.assertFalse(json.loads(out.getvalue())["collection_complete"])
        self.assertIn("Inspect execution.json and retained reports", err.getvalue())
        self.assertNotIn(str(self.root), err.getvalue())

    def test_fixed_scope_and_environment(self):
        with patch.dict(run_all.os.environ, {"PYTHONPATH": "unwanted", "VIRTUAL_ENV": "unwanted"}):
            self.assertNotIn("PYTHONPATH", run_all.environment())
            self.assertNotIn("VIRTUAL_ENV", run_all.environment())
        self.assertIn("3.14", run_all.invocation("climate-frozen"))
        self.assertIn("homeassistant==2026.11.3", run_all.invocation("cosa"))
        self.assertIn("3.14", run_all.invocation("cosa"))
        self.assertIn("3.14", run_all.invocation("ha-network"))
        self.assertEqual(run_all.invocation("kasa-energy", "locked-python"), ["locked-python", "-m", "examples.diff.kasa.compatibility"])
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
            self.assertEqual(run_all.main(["--scope", "consumers", "--check"]), 0)
        run.assert_not_called()
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertFalse(self.target.exists())

    def test_native_windows_preflight_and_execution_do_not_claim_full_success(self):
        with patch.object(run_all, "supports_native_climate", return_value=False), \
                patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "run") as run:
            for scope in ("all", "climate"):
                with self.subTest(scope=scope), redirect_stdout(io.StringIO()) as out:
                    self.assertEqual(run_all.main(["--check", "--scope", scope]), 2)
                    data = json.loads(out.getvalue())
                    self.assertEqual(data["status"], "error")
                    self.assertIn({"check": "native-climate-platform", "status": "unsupported"}, data["checks"])
                    self.assertIn("--scope consumers", data["note"])
                with redirect_stderr(io.StringIO()) as err:
                    self.assertEqual(run_all.main(["--scope", scope, "--output-dir", str(self.target)]), 2)
                    self.assertIn("--scope consumers", err.getvalue())
            self.assertEqual(run_all.preflight("consumers")["status"], "pass")
            run.assert_not_called()
            self.assertFalse(self.target.exists())

    def test_posix_preflight_keeps_full_catalog_available(self):
        with patch.object(run_all, "supports_native_climate", return_value=True), \
                patch.object(run_all.shutil, "which", return_value="/synthetic/tool"):
            for scope in ("all", "climate", "consumers"):
                self.assertEqual(run_all.preflight(scope)["status"], "pass")

    def test_missing_tool_before_execution(self):
        with patch.object(run_all.shutil, "which", return_value=None), \
                patch.object(run_all, "run") as run, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--ha-direct", "--scope", "consumers", "--output-dir", str(self.target)]), 2)
        run.assert_not_called()
        self.assertIn("Missing prerequisites: git, uv", err.getvalue())
        self.assertFalse(self.target.exists())

    def test_progress_does_not_contaminate_json_stdout(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute", side_effect=self.report), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--ha-direct", "--scope", "consumers", "--output-dir", str(self.target)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertIn("[1/2] cosa: starting", err.getvalue())
        self.assertIn("Collecting validated reports", err.getvalue())
        self.assertIn("collection/dashboard.html", err.getvalue())

    def test_quiet_suppresses_progress(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "execute", side_effect=self.report), \
                redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--ha-direct", "--quiet", "--scope", "consumers", "--output-dir", str(self.target)]), 0)
        self.assertEqual(json.loads(out.getvalue())["status"], "pass")
        self.assertEqual(err.getvalue(), "")

    def test_invalid_child_report_has_fixed_reason(self):
        def command(args, cwd, env, stdout, timeout):
            stdout.write(b"not-json")
            return 2
        with patch.object(run_all, "prepare_locked", return_value="locked-python"), patch.object(run_all, "command", side_effect=command):
            with self.assertRaisesRegex(run_all.ExecutionError, "^missing-or-invalid-report$"):
                run_all.execute("kasa-energy", self.root)

    def test_actual_child_output_exact_limit_and_exit(self):
        with patch.object(run_all, "MAX_BYTES", 64):
            out = io.BytesIO()
            code = run_all.command([sys.executable, "-c",
                                    "import sys; sys.stdout.buffer.write(b'x'*64); sys.exit(1)"],
                                   self.root, run_all.environment(), out, 10)
        self.assertEqual(code, 1)
        self.assertEqual(out.getvalue(), b"x" * 64)

    def test_actual_oversized_child_is_rejected_without_output(self):
        with patch.object(run_all, "MAX_BYTES", 64):
            out = io.BytesIO()
            with self.assertRaisesRegex(run_all.ExecutionError, "^child-output-limit$"):
                run_all.command([sys.executable, "-c",
                                 "import sys; sys.stdout.buffer.write(b'x'*65)"],
                                self.root, run_all.environment(), out, 10)
        self.assertEqual(out.getvalue(), b"")

    def test_actual_child_timeout_is_rejected_without_output(self):
        out = io.BytesIO()
        with self.assertRaises(subprocess.TimeoutExpired):
            run_all.command([sys.executable, "-c",
                             "import time; print('partial', flush=True); time.sleep(10)"],
                            self.root, run_all.environment(), out, 0.2)
        self.assertEqual(out.getvalue(), b"")

    def test_output_limit_is_recorded_and_other_case_continues(self):
        def execute(name, scratch):
            if name == "cosa":
                raise run_all.ExecutionError("child-output-limit")
            return self.report(name, scratch)
        with patch.object(run_all, "execute", side_effect=execute):
            result = run_all.run("consumers", self.target)
        self.assertEqual(result["status"], "error")
        self.assertFalse(result["collection_complete"])
        self.assertEqual(result["results"][0]["reason"], "child-output-limit")
        self.assertEqual(result["results"][1]["status"], "pass")
        self.assertFalse((self.target / "reports/cosa.json").exists())


    def test_network_scope_is_explicit_and_collects_three_cases(self):
        with patch.object(run_all, "execute", side_effect=self.report) as execute:
            result = run_all.run("network", self.target)
        self.assertEqual([call.args[0] for call in execute.call_args_list], ["network-chaos"])
        self.assertNotIn("network-chaos", run_all.SCOPES["all"])
        self.assertTrue(result["collection_complete"])
        manifest = json.loads((self.target / "collection/manifest.json").read_text())
        self.assertEqual(manifest["totals"]["passed"], 3)
        self.assertEqual(run_all.invocation("network-chaos", "locked-python"), ["locked-python", "examples/network-chaos/run_report.py"])

    def test_network_preflight_rejects_missing_or_unsupported_binary(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/uv"), \
                patch.object(run_all, "supports_native_network", return_value=True), \
                patch.dict(run_all.os.environ, {"FIXTUREKIT_TOXIPROXY": "relative"}):
            self.assertEqual(run_all.preflight("network")["status"], "error")
            self.assertEqual(run_all.preflight("all")["status"], "pass" if run_all.supports_native_climate() else "error")
        with patch.object(run_all.shutil, "which", return_value="/synthetic/uv"), \
                patch.object(run_all, "supports_native_network", return_value=False), \
                patch.object(run_all, "network_binary", return_value=self.root), \
                patch.object(run_all, "run") as run, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--scope", "network", "--output-dir", str(self.target)]), 2)
            self.assertIn("Linux and macOS", err.getvalue())
            run.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_network_child_exit_and_report_agree(self):
        def command(args, cwd, env, stdout, timeout):
            stdout.write(json.dumps(chaos_report()).encode())
            return 0
        with patch.object(run_all, "supports_native_network", return_value=True), \
                patch.object(run_all, "network_binary", return_value=self.root), \
                patch.object(run_all, "prepare_locked", return_value="locked-python"), \
                patch.object(run_all, "command", side_effect=command):
            self.assertEqual(run_all.execute("network-chaos", self.root), chaos_report())


    def test_kasa_network_scope_collection(self):
        from examples.studio.chaos_view import KASA_CASES
        report = {"schema_version": 1, "scenario": "kasa-network", "status": "pass",
                  "cases": [{"id": identity, "status": "pass"} for identity in KASA_CASES]}
        with patch.object(run_all, "execute", return_value=report) as execute:
            result = run_all.run("kasa-network", self.target)
        self.assertEqual([c.args[0] for c in execute.call_args_list], ["kasa-network"])
        self.assertTrue(result["collection_complete"])
        self.assertEqual(json.loads((self.target / "collection/manifest.json").read_text())["totals"]["passed"], 5)
        self.assertNotIn("kasa-network", run_all.SCOPES["all"])
        self.assertEqual(run_all.invocation("kasa-network", "locked-python"), ["locked-python", "examples/network-chaos/run_kasa_report.py"])

    def test_ha_network_scope_collection(self):
        from examples.studio.chaos_view import HA_CASES
        report = {"schema_version": 1, "scenario": "ha-network", "status": "pass",
                  "cases": [{"id": identity, "status": "pass"} for identity in HA_CASES]}
        with patch.object(run_all, "execute", return_value=report) as execute:
            result = run_all.run("ha-network", self.target)
        self.assertEqual([c.args[0] for c in execute.call_args_list], ["ha-network"])
        self.assertTrue(result["collection_complete"])
        self.assertEqual(json.loads((self.target / "collection/manifest.json").read_text())["totals"]["passed"], 3)
        self.assertNotIn("ha-network", run_all.SCOPES["all"])
        self.assertIn("homeassistant==2026.11.3", run_all.invocation("ha-network"))

    def test_extended_catalog_and_manifest(self):
        with patch.object(run_all, "execute", side_effect=self.report) as execute:
            result = run_all.run("extended", self.target)
        expected = ["climate-recovery", "climate-frozen", "cosa", "kasa-energy",
                    "network-chaos", "kasa-network", "ha-network"]
        self.assertEqual([call.args[0] for call in execute.call_args_list], expected)
        self.assertTrue(result["collection_complete"])
        manifest = json.loads((self.target / "collection/manifest.json").read_text())
        self.assertEqual(manifest["scope"], "extended")
        self.assertEqual(manifest["totals"], {"tests": 47, "passed": 47, "failed": 0, "skipped": 0})
        self.assertEqual(len(run_all.SCOPES["all"]), 4)

    def test_extended_requires_both_platform_checks_and_proxy(self):
        with patch.object(run_all.shutil, "which", return_value="/synthetic/tool"), \
                patch.object(run_all, "supports_native_network", return_value=False), \
                patch.object(run_all, "supports_native_climate", return_value=False), \
                patch.object(run_all, "network_binary", return_value=None), \
                patch.object(run_all, "run") as execute, redirect_stderr(io.StringIO()):
            result = run_all.preflight("extended")
            self.assertEqual(result["status"], "error")
            checks = {item["check"]: item["status"] for item in result["checks"]}
            self.assertEqual(checks["native-network-platform"], "unsupported")
            self.assertEqual(checks["native-climate-platform"], "unsupported")
            self.assertEqual(checks["toxiproxy-binary"], "missing")
            self.assertEqual(run_all.main(["--scope", "extended", "--output-dir", str(self.target)]), 2)
            execute.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_extended_incomplete_child_preserves_six_reports(self):
        def execute(name, scratch):
            if name == "kasa-network":
                raise run_all.ExecutionError("child-result-mismatch")
            return self.report(name, scratch)
        with patch.object(run_all, "execute", side_effect=execute):
            result = run_all.run("extended", self.target)
        self.assertEqual(result["status"], "error")
        self.assertFalse(result["collection_complete"])
        self.assertEqual(len(list((self.target / "reports").glob("*.json"))), 6)
        self.assertFalse((self.target / "collection").exists())

    def test_locked_setup_requires_hashes_and_binary_wheels(self):
        for name in ("network-chaos", "kasa-energy", "kasa-network"):
            with self.subTest(name=name), patch.object(run_all, "command", return_value=0) as cmd:
                python = run_all.prepare_locked(name, self.root)
                first, second = [c.args for c in cmd.call_args_list]
                self.assertEqual(first[0][:3], ["uv", "venv", "--python"])
                self.assertEqual(second[0][:3], ["uv", "pip", "sync"])
                self.assertIn("--require-hashes", second[0])
                self.assertIn("--only-binary", second[0])
                self.assertIn(":all:", second[0])
                self.assertEqual(second[0][-1], str(run_all.ROOT / "requirements" / "locks" / (name + ".txt")))
                self.assertEqual(second[0][4], str(python))

    def test_locked_install_failure_does_not_launch_report(self):
        for codes, reason in (([1], "locked-environment-failed"),
                              ([0, 1], "locked-install-failed")):
            with self.subTest(reason=reason), patch.object(run_all, "command", side_effect=codes) as cmd:
                with self.assertRaisesRegex(run_all.ExecutionError, "^" + reason + "$"):
                    run_all.execute("kasa-energy", self.root)
                self.assertEqual(cmd.call_count, len(codes))
                self.assertFalse((self.root / "observation.json").exists())

    def test_locked_invocation_requires_prepared_interpreter(self):
        for name in run_all.LOCKED:
            with self.assertRaises(ValueError):
                run_all.invocation(name)

    def test_missing_lock_preflight(self):
        with patch.object(run_all, "ROOT", self.root), patch.object(run_all.shutil, "which", return_value="uv"):
            (self.root / "examples/diff").mkdir(parents=True)
            (self.root / "examples/diff/requirements.txt").touch()
            result = run_all.preflight("consumers")
            self.assertEqual(result["status"], "error")
            self.assertIn({"check": "requirements", "status": "missing"}, result["checks"])

    def test_cli_default_policy_and_explicit_direct(self):
        for platform, direct, expected in ((True, False, True), (True, True, False),
                                           (False, False, False)):
            with self.subTest(platform=platform, direct=direct), \
                 patch.object(run_all, "supports_native_network", return_value=platform), \
                 patch.object(run_all.shutil, "which", return_value="tool"), \
                 patch.object(run_all, "run", return_value={"status": "pass", "collection_complete": True}) as run, \
                 redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                args = ["--scope", "consumers", "--output-dir", str(self.target)]
                if direct:
                    args.append("--ha-direct")
                self.assertEqual(run_all.main(args), 0)
                self.assertEqual(run.call_args.kwargs.get("ha_candidate", False), expected)
        self.assertFalse(run_all.default_ha_candidate("network"))

    def test_default_lock_missing_compiler_fails_without_fallback(self):
        with patch.object(run_all, "supports_native_network", return_value=True), \
             patch.object(run_all.shutil, "which", side_effect=lambda tool: None if tool == "cc" else "tool"), \
             patch.object(run_all, "run") as run, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(run_all.main(["--scope", "consumers", "--output-dir", str(self.target)]), 2)
            self.assertIn("cc", err.getvalue())
        run.assert_not_called()
        self.assertFalse(self.target.exists())

    def test_ha_candidate_requires_explicit_supported_scope(self):
        with patch.object(run_all.shutil, "which", return_value="tool"), \
             patch.object(run_all, "supports_native_network", return_value=True), \
             patch.object(run_all, "supports_native_climate", return_value=True):
            self.assertEqual(run_all.preflight("consumers", ha_candidate=True)["status"], "pass")
            self.assertEqual(run_all.preflight("climate", ha_candidate=True)["status"], "pass")
            checks = run_all.preflight("network", ha_candidate=True)["checks"]
            self.assertIn({"check": "ha-candidate-scope", "status": "unsupported"}, checks)
        with patch.object(run_all, "supports_native_network", return_value=False), \
             patch.object(run_all, "supports_native_climate", return_value=False):
            self.assertEqual(run_all.preflight("consumers", ha_candidate=True)["status"], "error")
            result = run_all.preflight("climate", ha_candidate=True)
            self.assertEqual(result["status"], "error")
            self.assertIn({"check": "native-climate-platform", "status": "unsupported"}, result["checks"])

    def test_candidate_build_and_install_are_fixed(self):
        with patch.object(run_all, "supports_native_network", return_value=True), patch.object(run_all, "command", return_value=0) as cmd:
            python = run_all.prepare_ha_candidate("cosa", self.root)
            args = [c.args[0] for c in cmd.call_args_list]
            self.assertIn("scripts/probe_ha_wheels.py", args[0])
            self.assertIn("--require-hashes", args[2])
            self.assertIn("--only-binary", args[2])
            self.assertEqual(args[2][-1], str(self.root / "ha-candidate/cosa.txt"))
            self.assertEqual(run_all.invocation("cosa", python), [str(python), "-m", "examples.diff.cosa.compatibility"])

    def test_climate_candidates_use_shared_fixed_lock_and_identity(self):
        for identity in run_all.SCOPES["climate"]:
            with self.subTest(identity=identity), patch.object(run_all, "supports_native_network", return_value=True), patch.object(run_all, "command", return_value=0) as cmd:
                python = run_all.prepare_ha_candidate(identity, self.root)
                self.assertEqual(cmd.call_args_list[2].args[0][-1], str(self.root / "ha-candidate/climate.txt"))
                self.assertEqual(run_all.invocation(identity, python),
                                 [str(python), "-m", "examples.scenario.run_lab", "--scenario", identity])
                self.assertIn("--with-requirements", run_all.invocation(identity))

    def test_climate_candidate_install_failure_no_fallback(self):
        for identity in run_all.SCOPES["climate"]:
            with self.subTest(identity=identity), patch.object(run_all, "supports_native_network", return_value=True), patch.object(run_all, "command", side_effect=[0, 0, 1]) as cmd:
                with self.assertRaisesRegex(run_all.ExecutionError, "locked-install-failed"):
                    run_all.execute(identity, self.root, ha_candidate=True)
                self.assertEqual(cmd.call_count, 3)
                self.assertFalse((self.root / "observation.json").exists())

    def test_candidate_build_failure_no_fallback(self):
        with patch.object(run_all, "supports_native_network", return_value=True), patch.object(run_all, "command", return_value=1) as cmd:
            with self.assertRaisesRegex(run_all.ExecutionError, "ha-candidate-build-failed"):
                run_all.prepare_ha_candidate("cosa", self.root)
            self.assertEqual(cmd.call_count, 1)

    def test_opt_in_only_marks_ha_reports(self):
        with patch.object(run_all, "execute", side_effect=lambda name, scratch, **kw: self.report(name, scratch)) as execute:
            result = run_all.run("consumers", self.target, ha_candidate=True)
        self.assertEqual(result["ha_dependency_mode"], "experimental-candidate")
        self.assertTrue(execute.call_args_list[0].kwargs["ha_candidate"])
        self.assertIsInstance(execute.call_args_list[0].kwargs["bundle"], run_all.CandidateBundle)
        self.assertEqual(execute.call_args_list[1].kwargs, {})

    def test_candidate_evidence_is_fixed_and_verified_before_copy(self):
        candidate = self.root / "candidate"
        candidate.mkdir()
        output = self.root / "evidence"
        hashes = {}
        for name in run_all.CANDIDATE_EVIDENCE_FILES:
            raw = name.encode()
            (candidate / name).write_bytes(raw)
            hashes[name] = hashlib.sha256(raw).hexdigest()
        evidence = {"schema_version": 1, "status": "observed-not-attested",
                    "output_sha256": hashes}
        (candidate / "toolchain-evidence.json").write_text(json.dumps(evidence))
        (candidate / "unrelated.whl").touch()
        (candidate / "climate.txt").write_text("tampered")
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            run_all.retain_candidate_evidence(candidate, output)
        self.assertFalse(output.exists())
        (candidate / "climate.txt").write_text("climate.txt")
        run_all.retain_candidate_evidence(candidate, output)
        self.assertEqual(set(p.name for p in output.iterdir()),
                         set(run_all.CANDIDATE_EVIDENCE_FILES) | {"toolchain-evidence.json"})
        with self.assertRaises(FileExistsError):
            run_all.retain_candidate_evidence(candidate, output)

    def test_bundle_reuses_only_successful_build(self):
        root = self.root / "bundle"
        root.mkdir()
        bundle = run_all.CandidateBundle(root)
        def build(path):
            path.mkdir()
            (path / "marker").write_text("verified")
            return path
        with patch.object(run_all, "build_ha_candidate", side_effect=build) as builder:
            first = bundle.get()
            self.assertEqual(bundle.get(), first)
            self.assertEqual(builder.call_count, 1)
            self.assertEqual((first / "marker").read_text(), "verified")
            self.assertEqual(list(root.iterdir()), [first])

    def test_bundle_failed_attempt_is_not_reused(self):
        root = self.root / "bundle"
        root.mkdir()
        bundle = run_all.CandidateBundle(root)
        def build(path):
            path.mkdir()
            if bundle.ready is None and not attempts:
                attempts.append(path)
                (path / "partial").touch()
                raise run_all.ExecutionError("ha-candidate-build-failed")
            attempts.append(path)
            return path
        attempts = []
        with patch.object(run_all, "build_ha_candidate", side_effect=build):
            with self.assertRaisesRegex(run_all.ExecutionError, "ha-candidate-build-failed"):
                bundle.get()
            self.assertIsNone(bundle.ready)
            self.assertEqual(list(root.iterdir()), [])
            ready = bundle.get()
        self.assertNotEqual(attempts[0], attempts[1])
        self.assertFalse((ready / "partial").exists())

    def test_climate_reports_share_bundle_but_not_runtime_scratch(self):
        with patch.object(run_all, "execute", side_effect=lambda name, scratch, **kw: self.report(name, scratch)) as execute:
            result = run_all.run("climate", self.target, ha_candidate=True)
        first, second = execute.call_args_list
        self.assertIs(first.kwargs["bundle"], second.kwargs["bundle"])
        self.assertNotEqual(first.args[1], second.args[1])
        self.assertFalse(first.kwargs["bundle"].root.exists())
        self.assertEqual(result["status"], "pass")

    @unittest.skipUnless(os.name == "posix", "POSIX process-group cleanup")
    def test_failed_command_stops_descendants(self):
        # A short-lived synthetic descendant writes a marker only if it
        # survives cleanup. Test both captured output and quiet setup.
        for mode in ("pipe-timeout", "quiet-timeout", "overflow", "nonzero"):
            with self.subTest(mode=mode):
                ready = self.root / (mode + "-ready")
                late = self.root / (mode + "-late")
                worker = ("import pathlib,time; pathlib.Path(%r).touch(); "
                          "time.sleep(1.5); pathlib.Path(%r).touch()") % (str(ready), str(late))
                parent = ("import subprocess,sys,time,pathlib; "
                          "subprocess.Popen([sys.executable,'-c',%r]); "
                          "p=pathlib.Path(%r); "
                          "exec('while not p.exists(): time.sleep(0.01)'); ") % (worker, str(ready))
                if mode == "pipe-timeout":
                    parent += "sys.exit(0)"  # descendant retains stdout
                elif mode == "quiet-timeout":
                    parent += "time.sleep(4)"
                elif mode == "overflow":
                    parent += "sys.stdout.buffer.write(b'x'*65); sys.stdout.flush(); time.sleep(4)"
                else:
                    parent += "sys.exit(1)"
                output = subprocess.DEVNULL if mode in ("quiet-timeout", "nonzero") else io.BytesIO()
                args = [sys.executable, "-c", parent]
                with patch.object(run_all, "MAX_BYTES", 64):
                    if mode == "nonzero":
                        self.assertEqual(run_all.command(args, self.root, run_all.environment(), output, 1), 1)
                    else:
                        expected = run_all.ExecutionError if mode == "overflow" else subprocess.TimeoutExpired
                        with self.assertRaises(expected):
                            run_all.command(args, self.root, run_all.environment(), output, 0.8)
                self.assertTrue(ready.exists(), "descendant was not started")
                time.sleep(1.6)
                self.assertFalse(late.exists(), "descendant survived cleanup")

    def test_environment_removes_ambient_package_and_python_overrides(self):
        supplied = {"UV_NO_INDEX": "1", "UV_INDEX_URL": "https://invalid.example",
                    "UV_CONFIG_FILE": "untrusted.toml", "UV_PYTHON": "missing",
                    "UV_NO_CONFIG": "0", "UV_OFFLINE": "1", "PIP_TARGET": "elsewhere",
                    "PIP_CONFIG_FILE": "untrusted.ini", "PYTHONUSERBASE": "elsewhere",
                    "PYTHONNOUSERSITE": "0", "PYTHONPATH": "unwanted",
                    "PYTHONSTARTUP": "unwanted", "PYTHONHOME": "unwanted",
                    "VIRTUAL_ENV": "unwanted", "__PYVENV_LAUNCHER__": "unwanted",
                    "uv_extra_index_url": "unwanted", "HTTPS_PROXY": "trusted-proxy",
                    "FIXTUREKIT_TOXIPROXY": "/trusted/proxy"}
        with patch.dict(run_all.os.environ, supplied):
            before = dict(run_all.os.environ)
            env = run_all.environment()
            self.assertEqual(dict(run_all.os.environ), before)
            for key in supplied:
                if key not in ("UV_NO_CONFIG", "PYTHONNOUSERSITE", "HTTPS_PROXY", "FIXTUREKIT_TOXIPROXY"):
                    self.assertNotIn(key, env)
            self.assertEqual(env["UV_NO_CONFIG"], "1")
            self.assertEqual(env["PYTHONNOUSERSITE"], "1")
            self.assertEqual(env["HTTPS_PROXY"], "trusted-proxy")
            self.assertEqual(env["FIXTUREKIT_TOXIPROXY"], "/trusted/proxy")
            consumer = self.root / "consumer"
            self.assertEqual(run_all.environment(consumer)["PYTHONPATH"],
                             os.pathsep.join((str(run_all.ROOT), str(consumer))))

    def test_actual_child_does_not_receive_python_or_uv_overrides(self):
        with patch.dict(run_all.os.environ, {"UV_OFFLINE": "1", "PYTHONPATH": "unexpected",
                                             "PYTHONNOUSERSITE": "0", "PIP_TARGET": "unexpected"}):
            out = io.BytesIO()
            code = run_all.command([sys.executable, "-c",
                "import os,sys,json; print(json.dumps([os.getenv('UV_OFFLINE'),os.getenv('PYTHONPATH'),os.getenv('PIP_TARGET'),os.getenv('UV_NO_CONFIG'),sys.flags.no_user_site]))"],
                self.root, run_all.environment(), out, 10)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out.getvalue()), [None, None, None, "1", 1])
