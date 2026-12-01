import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_file, main


class OverkizProfileTests(unittest.TestCase):
    def rules(self, data, profile="overkiz", **kwargs):
        return {f.rule for f in audit_json(data, profile, **kwargs)}

    def state(self, value, name="core:SerialNumber"):
        return {"states": [{"value": value, "name": name}]}

    def test_generic_unchanged(self):
        self.assertEqual(self.rules(self.state("SYNTHETIC_SERIAL"), "generic"), set())

    def test_serial_flagged(self):
        self.assertEqual(self.rules(self.state("SYNTHETIC_SERIAL")), {"overkiz-unmasked-state"})

    def test_masked_values(self):
        for value in ("*", "*:*:*:*:*:*", "* *", "", None, "**REDACTED**"):
            with self.subTest(value=value):
                self.assertEqual(self.rules(self.state(value)), set())

    def test_partial_mask_rejected(self):
        for value in ("***ABC", "1234*", " ", {"masked": True}, 42, False):
            with self.subTest(value=value):
                self.assertIn("overkiz-unmasked-state", self.rules(self.state(value)))

    def test_other_states_unchanged(self):
        self.assertEqual(self.rules(self.state("closed", "core:OpenClosedState")), set())

    def test_mac_rule_retained(self):
        self.assertEqual(self.rules(self.state("02:00:00:00:00:01", "core:NetworkMacState")),
                         {"mac", "overkiz-unmasked-state"})

    def test_policy_does_not_disable_semantic_rule(self):
        value = "02:00:00:00:00:01"
        policy = {"version": 1, "placeholders": [
            {"path": ["states", 0, "value"], "rule": "mac", "value": value}]}
        self.assertEqual(self.rules(self.state(value, "core:NetworkMacState"), policy=policy),
                         {"overkiz-unmasked-state"})

    def test_unknown_name_shape(self):
        self.assertEqual(self.rules({"name": [], "value": "demo"}), set())

    def test_cli_no_value(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-name.json"
            path.write_text(json.dumps(self.state("SYNTHETIC_SERIAL")))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--profile", "overkiz", str(path)]), 1)
            self.assertIn("overkiz-unmasked-state", out.getvalue())
            self.assertNotIn("SYNTHETIC_SERIAL", out.getvalue())
            self.assertNotIn("private-name", out.getvalue())

    def test_text_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.txt"
            path.write_text("demo")
            with self.assertRaises(ValueError):
                audit_file(path, "overkiz")
