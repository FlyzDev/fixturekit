import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_file, main


class KasaProfileTests(unittest.TestCase):
    def rules(self, data, profile="kasa", **kwargs):
        return {f.rule for f in audit_json(data, profile, **kwargs)}

    def test_exact_pairing_fields(self):
        for key in ("setup_code", "setup_payload", "mfi_setup_code",
                    "mfi_setup_id", "mfi_token_token", "mfi_token_uuid"):
            with self.subTest(key=key):
                self.assertEqual(self.rules({"get_device_info": {key: "SYNTHETIC"}}),
                                 {"kasa-unmasked-pairing"})

    def test_zero_mask_and_explicit_placeholders(self):
        for value in ("000-00-000", "00:0000", "000000", "", None, "**REDACTED**"):
            with self.subTest(value=value):
                self.assertEqual(self.rules({"setup_code": value}), set())

    def test_partial_mask_or_wrong_type_rejected(self):
        for value in ("000X", "1234", "---", 0, False, [], {}):
            with self.subTest(value=value):
                self.assertIn("kasa-unmasked-pairing", self.rules({"setup_payload": value}))

    def test_generic_and_unrelated_fields_unchanged(self):
        self.assertEqual(self.rules({"setup_code": "SYNTHETIC"}, "generic"), set())
        self.assertEqual(self.rules({"model": "DEMO", "setup_state": "ready"}), set())

    def test_nested_list(self):
        self.assertEqual(self.rules({"children": [{"mfi_setup_id": "SYNTHETIC"}]}),
                         {"kasa-unmasked-pairing"})

    def test_generic_checks_still_apply(self):
        self.assertEqual(self.rules({"setup_code": "000", "password": "SYNTHETIC"}),
                         {"sensitive-field"})

    def test_mac_exception_does_not_waive_pairing_rule(self):
        value = "02:00:00:00:00:01"
        policy = {"version": 1, "placeholders": [
            {"path": ["setup_code"], "rule": "mac", "value": value}]}
        self.assertEqual(self.rules({"setup_code": value}, policy=policy),
                         {"kasa-unmasked-pairing"})

    def test_cli_no_matched_value_or_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-fixture.json"
            path.write_text(json.dumps({"setup_code": "SYNTHETIC"}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--profile", "kasa", str(path)]), 1)
            self.assertIn("kasa-unmasked-pairing", out.getvalue())
            self.assertNotIn("SYNTHETIC", out.getvalue())
            self.assertNotIn("private-fixture", out.getvalue())

    def test_text_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.txt"
            path.write_text("demo")
            with self.assertRaises(ValueError):
                audit_file(path, "kasa")
