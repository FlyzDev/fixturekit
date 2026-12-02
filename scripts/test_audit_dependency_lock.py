import unittest
import os
import sys
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
import audit_dependency_lock as audit
from audit_dependency_lock import assess, check_direct_pins, ROOT


class AuditCoverageTests(unittest.TestCase):
    def test_complete_and_affected(self):
        result = assess("Example_Name==1.0\n", {"dependencies": [
            {"name": "example-name", "version": "1.0", "vulns": []}]})
        self.assertEqual(result, {"packages": 1, "affected": 0})
        self.assertEqual(assess("example==1\n", {"dependencies": [
            {"name": "example", "version": "1", "vulns": [{"id": "test"}]}]})["affected"], 1)

    def test_incomplete_mismatched_and_skipped(self):
        for rows in ([], [{"name": "x", "version": "2", "vulns": []}],
                     [{"name": "x", "skip_reason": "unknown"}],
                     [{"name": "x", "version": "1", "vulns": []}] * 2):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                assess("x==1\n", {"dependencies": rows})

    def test_direct_pins_match_and_drift_rejected(self):
        for name in ("replay", "kasa-energy", "kasa-network", "network-chaos"):
            lock = (ROOT / "requirements" / "locks" / (name + ".txt")).read_text()
            check_direct_pins(name, lock)
            with self.assertRaises(ValueError):
                check_direct_pins(name, lock.replace("iot-fixturekit==0.1.0a9", "iot-fixturekit==0.1.0a7"))

    def test_duplicate_inventory(self):
        with self.assertRaises(ValueError):
            assess("x_y==1\nx-y==1\n", {"dependencies": []})


    def test_audit_children_use_fixed_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "audit"
            def check_env(env):
                for key in ("UV_OFFLINE", "PIP_TARGET", "PYTHONPATH"):
                    self.assertNotIn(key, env)
                self.assertEqual(env["UV_NO_CONFIG"], "1")
                self.assertEqual(env["PYTHONNOUSERSITE"], "1")
            def fake_run(args, **kwargs):
                check_env(kwargs["env"])
                self.assertGreater(kwargs["timeout"], 0)
                if "pip_audit" in args:
                    (output / "advisories.json").write_text(json.dumps({"dependencies": [
                        {"name": "iot-fixturekit", "version": "0.1.0a9", "vulns": []}]}))
                return type("Result", (), {"returncode": 0})()
            def fake_inventory(args, **kwargs):
                check_env(kwargs["env"])
                return "iot-fixturekit==0.1.0a9\n"
            with patch.dict(os.environ, {"UV_OFFLINE": "1", "PIP_TARGET": "bad", "PYTHONPATH": "bad"}), \
                    patch.object(audit.sys, "argv", ["audit", "network-chaos", "--output-dir", str(output)]), \
                    patch.object(audit, "PYTHON", {"network-chaos": sys.version_info[:2]}), \
                    patch.object(audit.subprocess, "run", side_effect=fake_run) as run, \
                    patch.object(audit.subprocess, "check_output", side_effect=fake_inventory):
                self.assertEqual(audit.main(), 0)
                self.assertEqual(run.call_count, 3)
                self.assertEqual(os.environ["UV_OFFLINE"], "1")


if __name__ == "__main__":
    unittest.main()
