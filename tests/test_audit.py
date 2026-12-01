import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_text, main


class AuditTests(unittest.TestCase):
    def rules(self, findings):
        return {f.rule for f in findings}

    def test_safe_placeholders(self):
        self.assertEqual(audit_json({"email": "user@example.invalid", "mac": "00:00:00:00:00:00",
                                     "access_token": "<redacted>"}), [])

    def test_nested_sensitive_field(self):
        self.assertEqual(self.rules(audit_json({"x": [{"access-token": "demo"}]})), {"sensitive-field"})

    def test_sensitive_nonstring(self):
        self.assertEqual(self.rules(audit_json({"password": {"nested": 1}})), {"sensitive-field"})

    def test_email(self):
        self.assertEqual(self.rules(audit_text("test@demo.test")), {"email"})

    def test_mac(self):
        self.assertEqual(self.rules(audit_text("02:00:00:00:00:01")), {"mac"})

    def test_jwt_shape(self):
        self.assertEqual(self.rules(audit_text("eyJabcdefghij.eyJabcdefghij.abcdefghijklmnopqrst")), {"jwt"})

    def test_private_key_marker(self):
        self.assertEqual(self.rules(audit_text("-----BEGIN EC PRIVATE KEY-----")), {"private-key"})

    def test_tuya_clean(self):
        self.assertEqual(audit_json({"category": "cz", "product_id": "demo",
                                    "status": {"device_info": ""}}, "tuya"), [])

    def test_tuya_flags(self):
        self.assertEqual(self.rules(audit_json({"id": "demo", "category": "cz",
            "product_id": "demo", "status": {"device_info": "synthetic"}}, "tuya")),
            {"tuya-forbidden-root", "tuya-device-info"})

    def test_tuya_malformed(self):
        self.assertEqual(self.rules(audit_json({"status": []}, "tuya")),
                         {"tuya-shape", "tuya-status-shape"})

    def test_json_escaped_values(self):
        self.assertEqual(self.rules(audit_json(json.loads(r'{"x":"demo\u0040demo.test"}'))), {"email"})

    def run_cli(self, content):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "secret-filename.json"
            path.write_text(content)
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = main([str(path)])
            return code, buffer.getvalue()

    def test_cli_no_secret_or_path(self):
        code, output = self.run_cli('{"password":"SECRET_VALUE"}')
        self.assertEqual(code, 1)
        self.assertNotIn("SECRET_VALUE", output)
        self.assertNotIn("secret-filename", output)
        self.assertIn("sensitive-field", output)

    def test_cli_invalid(self):
        code, output = self.run_cli('{"x": "SECRET_VALUE", "x": 1}')
        self.assertEqual(code, 2)
        self.assertNotIn("SECRET_VALUE", output)

    def test_cli_clean(self):
        self.assertEqual(self.run_cli('{"status":true}')[0], 0)
