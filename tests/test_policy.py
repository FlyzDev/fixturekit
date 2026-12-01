import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_file, main
from iot_fixturekit.policy import compile_policy

MAC = "02:00:00:00:00:01"


def policy(path=None, rule="mac", value=MAC):
    return {"version": 1, "placeholders": [
        {"path": ["status", "mac"] if path is None else path, "rule": rule, "value": value}
    ]}


class PolicyTests(unittest.TestCase):
    def test_default_still_flags(self):
        self.assertTrue(audit_json({"status": {"mac": MAC}}))

    def test_exact_path_and_value(self):
        self.assertEqual(audit_json({"status": {"mac": MAC}}, policy=policy()), [])
        self.assertTrue(audit_json({"status": {"mac": "02:00:00:00:00:02"}}, policy=policy()))

    def test_same_value_elsewhere_not_suppressed(self):
        self.assertTrue(audit_json({"status": {"mac": MAC}, "other": MAC}, policy=policy()))

    def test_full_value_only(self):
        self.assertTrue(audit_json({"status": {"mac": "prefix " + MAC}}, policy=policy()))

    def test_array_index_type(self):
        value = {"devices": [{"mac": MAC}]}
        self.assertFalse(audit_json(value, policy=policy(["devices", 0, "mac"])))
        self.assertTrue(audit_json(value, policy=policy(["devices", "0", "mac"])))

    def test_key_not_suppressed(self):
        self.assertTrue(audit_json({MAC: MAC}, policy=policy([MAC])))

    def test_sensitive_field_not_suppressed(self):
        self.assertEqual({f.rule for f in audit_json({"password": MAC}, policy=policy(["password"]))},
                         {"sensitive-field"})

    def test_tuya_structural_rules_not_suppressed(self):
        data = {"category": "cz", "product_id": "demo", "id": MAC}
        self.assertEqual({f.rule for f in audit_json(data, "tuya", policy=policy(["id"]))},
                         {"tuya-forbidden-root"})

    def test_malformed_policies(self):
        cases = [None, {}, {"version": True, "placeholders": []},
                 policy(["*"]), policy([True]), policy([], "mac"),
                 policy(rule="sensitive-field"), policy(value="not-a-mac"),
                 {"version": 1, "placeholders": policy()["placeholders"] * 2}]
        for bad in cases:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compile_policy(bad)

    def test_text_does_not_accept_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            file = Path(directory) / "fixture.txt"
            file.write_text(MAC)
            with self.assertRaises(ValueError):
                audit_file(file, policy=policy())

    def test_cli_explicit_policy_and_invalid_policy(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.json"
            config = Path(directory) / "policy.json"
            fixture.write_text(json.dumps({"status": {"mac": MAC}}))
            config.write_text(json.dumps(policy()))
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([str(fixture), "--policy", str(config)]), 0)
            self.assertNotIn(MAC, output.getvalue())
            config.write_text("null")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([str(fixture), "--policy", str(config)]), 2)
            self.assertIn("invalid-placeholder-policy", output.getvalue())
