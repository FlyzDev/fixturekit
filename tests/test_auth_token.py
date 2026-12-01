import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, main


class AuthTokenTests(unittest.TestCase):
    def test_observed_vendor_key_and_normalized_aliases(self):
        for key in ("authToken", "auth_token", "auth-token", "AUTH_TOKEN"):
            with self.subTest(key=key):
                self.assertEqual({f.rule for f in audit_json({"data": {key: "SYNTHETIC"}})},
                                 {"sensitive-field"})

    def test_explicit_placeholders_and_null(self):
        for value in (None, "", "<redacted>", "**REDACTED**", "__REDACTED__"):
            with self.subTest(value=value):
                self.assertEqual(audit_json({"authToken": value}), [])

    def test_unrelated_fields_not_matched(self):
        self.assertEqual(audit_json({"authTokenExpiry": 123, "authTokenRequired": True}), [])

    def test_cli_no_matched_value_or_path(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-name.json"
            path.write_text(json.dumps({"authToken": "SYNTHETIC_NOT_A_CREDENTIAL"}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(path)]), 1)
            self.assertIn("sensitive-field", out.getvalue())
            self.assertNotIn("SYNTHETIC_NOT_A_CREDENTIAL", out.getvalue())
            self.assertNotIn("private-name", out.getvalue())
