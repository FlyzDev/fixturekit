import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit import FixtureError, build_fixture, project


class ProjectionTests(unittest.TestCase):
    def test_unknown_fields_removed(self):
        self.assertEqual(project({"ok": True, "secret": "sample"},
                                 {"type": "object", "fields": {"ok": {"type": "boolean"}}}),
                         {"ok": True})

    def test_nested_projection(self):
        rule = {"type": "array", "items": {"type": "object", "fields": {
            "enabled": {"type": "boolean"}}}}
        self.assertEqual(project([{"enabled": False, "secret": "x"}], rule),
                         [{"enabled": False}])

    def test_missing_required_field(self):
        with self.assertRaises(FixtureError):
            project({}, {"type": "object", "fields": {"x": {"type": "boolean"}}})

    def test_string_rejected(self):
        with self.assertRaises(FixtureError):
            project("secret", {"type": "string"})

    def test_enum_rejects_unknown(self):
        with self.assertRaises(FixtureError):
            project("secret", {"type": "enum", "values": ["off"]})

    def test_enum_accepts_known(self):
        self.assertEqual(project("off", {"type": "enum", "values": ["off"]}), "off")

    def test_boolean_not_number(self):
        with self.assertRaises(FixtureError):
            project(True, {"type": "number", "min": 0, "max": 1})

    def test_nonfinite(self):
        with self.assertRaises(FixtureError):
            project(float("nan"), {"type": "number", "min": 0, "max": 1})

    def test_bounds(self):
        with self.assertRaises(FixtureError):
            project(5, {"type": "integer", "min": 0, "max": 1})

    def test_number_requires_bounds(self):
        with self.assertRaises(FixtureError):
            project(0, {"type": "number"})

    def test_array_limit(self):
        with self.assertRaises(FixtureError):
            project([True, False], {"type": "array", "max_items": 1,
                                   "items": {"type": "boolean"}})

    def test_unknown_policy_key(self):
        with self.assertRaises(FixtureError):
            project(True, {"type": "boolean", "secret": True})

    def test_versioned_envelope(self):
        self.assertEqual(build_fixture(True, {"type": "boolean"}, profile="demo"),
                         {"schema_version": 1, "profile": "demo", "data": True})

    def test_invalid_profile(self):
        with self.assertRaises(FixtureError):
            build_fixture(True, {"type": "boolean"}, profile="../demo")

    def test_demo_cli(self):
        cmd = [sys.executable, "-m", "iot_fixturekit.cli",
               "examples/synthetic-diagnostics.json", "--policy",
               "examples/synthetic-policy.json", "--profile", "demo"]
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        self.assertNotIn("NOT_A_REAL_SECRET", result.stdout)
        self.assertNotIn("DEMO-SERIAL", result.stdout)
        self.assertNotIn("example.invalid", result.stdout)
        self.assertEqual(json.loads(result.stdout)["data"]["data"]["device"]["status"]["power_w"], 42.5)

    def test_cli_rejects_duplicate_keys_without_leak(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample.json"
            path.write_text('{"secret":"DEMO_SECRET","secret":true}')
            result = subprocess.run([sys.executable, "-m", "iot_fixturekit.cli",
                                     str(path), "--policy", "examples/synthetic-policy.json",
                                     "--profile", "demo"], capture_output=True, text=True)
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("DEMO_SECRET", result.stderr)


if __name__ == "__main__":
    unittest.main()
