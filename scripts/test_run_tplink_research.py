"""Exercise research runner failure and output directory boundaries."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import run_tplink_research as runner


class RunnerTests(unittest.TestCase):
    def setUp(self):
        # Mock failure messages may render call arguments, including env.
        # Never give subprocess mocks the operator's real environment.
        patcher = patch.dict(os.environ, {"PATH": os.defpath, "LANG": "C"}, clear=True)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_lifecycle_environment_excludes_host_credentials(self):
        home = Path("/scratch/home")
        source = {"PATH": "/usr/bin", "LANG": "C", "HOME": "/private",
                  "TYPESAFE_API_KEY": "synthetic-only", "SSH_AUTH_SOCK": "/agent",
                  "HTTPS_PROXY": "synthetic-proxy", "PYTEST_ADDOPTS": "bad",
                  "XDG_CONFIG_HOME": "/private/config", "UNRECOGNIZED": "secret"}
        actual = runner.lifecycle_environment(source, home)
        self.assertEqual(set(actual), {"PATH", "LANG", "HOME", "XDG_CONFIG_HOME",
                         "XDG_CACHE_HOME", "XDG_DATA_HOME", "PYTHONNOUSERSITE",
                         "UV_NO_CONFIG", "PYTEST_DISABLE_PLUGIN_AUTOLOAD"})
        self.assertEqual(actual["HOME"], str(home))
        self.assertEqual(actual["PYTEST_DISABLE_PLUGIN_AUTOLOAD"], "1")
        self.assertNotIn("synthetic-only", actual.values())

    def test_explicit_homeassistant_first_plugin_order(self):
        cmd = runner.lifecycle_command(Path("python"), Path("report.xml"))
        self.assertEqual(cmd[1], "-c")
        self.assertTrue(cmd[2].startswith("import homeassistant; import pytest;"))
        self.assertEqual([cmd[i+1] for i, arg in enumerate(cmd) if arg == "-p"],
                         ["pytest_homeassistant.bootstrap", "pytest_asyncio.plugin", "pytest_socket"])

    def test_existing_output_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            marker = output / "keep.txt"
            marker.write_text("untouched")
            with patch.object(runner, "preflight"), patch.object(runner.subprocess, "run") as child:
                with self.assertRaises(FileExistsError):
                    runner.run(output)
            child.assert_not_called()
            self.assertEqual(marker.read_text(), "untouched")
            self.assertEqual(list(output.iterdir()), [marker])

    def test_build_failure_records_only_stage_and_cleans_scratch(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            with patch.object(runner, "preflight"), patch.object(runner, "snapshot", return_value={}), patch.object(runner, "check_research_inputs"), patch.object(
                runner.subprocess, "run",
                side_effect=subprocess.CalledProcessError(9, ["private-argument"]),
            ) as child:
                self.assertEqual(runner.run(output), 2)
            self.assertEqual(child.call_args.kwargs["env"]["PYTEST_DISABLE_PLUGIN_AUTOLOAD"], "1")
            scratch = Path(child.call_args.args[0][-1]).parent
            self.assertFalse(scratch.exists())
            result = json.loads((output / "execution.json").read_text())
            self.assertEqual(result["status"], "error")
            self.assertEqual(result["stage"], "build")
            self.assertNotIn("private-argument", json.dumps(result))
            self.assertEqual({p.name for p in output.iterdir()}, {"execution.json"})

    def test_inventory_mismatch_stops_before_audit_or_lifecycle(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            def child(args, **kwargs):
                args = [str(a) for a in args]
                if args[-1].endswith("/ha"):
                    base = Path(args[-1])
                    base.mkdir()
                    (base / "toolchain-evidence.json").write_text("{}")
                elif args[-1].endswith("/prepared"):
                    prepared = Path(args[-1])
                    prepared.mkdir()
                    (prepared / "build-evidence.json").write_text("{}")
                    (prepared / "tplink.txt").write_bytes(b"expected==1 " + bytes([92, 10]))
                elif args[-1] == runner.INVENTORY:
                    kwargs["stdout"].write("unexpected==1\n")
                elif "-m" in args and "pip_audit" in args:
                    self.fail("audit started after wrong inventory")
                elif "--junitxml" in args:
                    self.fail("lifecycle started after wrong inventory")
                return subprocess.CompletedProcess(args, 0)
            with patch.object(runner, "preflight"), patch.object(runner, "snapshot", return_value={}), patch.object(runner, "check_research_inputs"), \
                 patch.object(runner.sys, "platform", "linux"), patch.object(runner.subprocess, "run", side_effect=child):
                self.assertEqual(runner.run(output), 2)
            result = json.loads((output / "execution.json").read_text())
            self.assertEqual(result["stage"], "inventory")
            self.assertEqual(result["status"], "error")
            self.assertFalse((output / "advisories.json").exists())
            self.assertFalse((output / "lifecycle.json").exists())

    def test_stale_source_stops_before_build(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            with patch.object(runner, "preflight"), patch.object(runner, "snapshot", return_value={
                    "revision": "a" * 40, "source_sha256": {"fixed.py": "0" * 64}}), \
                    patch.object(runner, "git_bytes", return_value=b"committed"), \
                    patch.object(runner.subprocess, "run") as child:
                with self.assertRaisesRegex(ValueError, "committed revision"):
                    runner.run(output)
                child.assert_not_called()
            self.assertFalse(output.exists())

    def test_direct_pin_drift(self):
        lock = b"python-kasa==0.13.0 " + bytes([92, 10])
        with patch.object(runner.sys, "platform", "linux"):
            runner.check_direct_inputs("python-kasa[speedups]==0.13.0", lock)
            for source in ("python-kasa==0.12.0", "python-kasa>=0.13.0", "",
                           "python-kasa==0.13.0\npython-kasa==0.13.0"):
                with self.assertRaises(ValueError):
                    runner.check_direct_inputs(source, lock)

    def test_failed_preflight_creates_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "evidence"
            with patch.object(runner, "preflight", side_effect=ValueError("missing tool")):
                with self.assertRaises(ValueError):
                    runner.run(output)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
