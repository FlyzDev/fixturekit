import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_file, main


class PyISYoxProfileTests(unittest.TestCase):
    def rules(self, data, profile="pyisyox"):
        return {f.rule for f in audit_json(data, profile)}

    def test_nested_ssl_rejected(self):
        self.assertEqual(self.rules({"data": {"ssl": {"sample": "SYNTHETIC"}}}),
                         {"pyisyox-unmasked-ssl"})

    def test_generic_unchanged(self):
        self.assertEqual(self.rules({"ssl": {"sample": "SYNTHETIC"}}, "generic"), set())

    def test_explicit_placeholders(self):
        for value in (None, "", "<redacted>", "**REDACTED**", "__REDACTED__"):
            with self.subTest(value=value):
                self.assertEqual(self.rules({"ssl": value}), set())

    def test_nonplaceholder_types(self):
        for value in ({}, [], True, 0, "SYNTHETIC"):
            with self.subTest(value=value):
                self.assertEqual(self.rules({"ssl": value}), {"pyisyox-unmasked-ssl"})

    def test_exact_key_and_nested_list(self):
        self.assertEqual(self.rules({"ssl_enabled": True, "items": [{"ssl": "SYNTHETIC"}]}),
                         {"pyisyox-unmasked-ssl"})

    def test_generic_rules_still_apply(self):
        self.assertEqual(self.rules({"ssl": "<redacted>", "password": "SYNTHETIC"}),
                         {"sensitive-field"})

    def test_cli_reports_rule_only(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-fixture.json"
            path.write_text(json.dumps({"ssl": {"sample": "SYNTHETIC"}}))
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                self.assertEqual(main(["--profile", "pyisyox", str(path)]), 1)
            self.assertIn("pyisyox-unmasked-ssl", output.getvalue())
            self.assertNotIn("SYNTHETIC", output.getvalue())
            self.assertNotIn("private-fixture", output.getvalue())

    def test_text_requires_generic(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.txt"
            path.write_text("demo")
            with self.assertRaises(ValueError):
                audit_file(path, "pyisyox")
