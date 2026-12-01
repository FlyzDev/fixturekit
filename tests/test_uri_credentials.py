import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, audit_text, main


class UriCredentialTests(unittest.TestCase):
    def rules(self, findings):
        return {f.rule for f in findings}

    def test_tapo_password_equivalent_in_nested_config(self):
        uri = "tapo://admin:" + "A" * 64 + "@192.0.2.10/?deviceId=SYNTHETIC"
        self.assertIn("uri-credentials", self.rules(audit_json({"streams": {"demo": [uri]}})))

    def test_common_schemes_and_percent_encoded_userinfo(self):
        for scheme in ("https", "RTSP", "mqtts", "sftp"):
            with self.subTest(scheme=scheme):
                self.assertIn("uri-credentials", self.rules(audit_text(
                    scheme + "://demo:p%40ss@192.0.2.10/path")))

    def test_no_credential_authority(self):
        for text in ("https://192.0.2.10:8123/path", "tapo://192.0.2.10/path",
                     "https://192.0.2.10/path@thing", "https://demo@192.0.2.10/"):
            with self.subTest(text=text):
                self.assertNotIn("uri-credentials", self.rules(audit_text(text)))

    def test_escaped_json_authority(self):
        self.assertIn("uri-credentials", self.rules(audit_json(
            json.loads(r'{"source":"rtsp://demo:synthetic\u0040192.0.2.10/path"}'))))

    def test_cli_only_rule_and_line(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "synthetic-private-name.json"
            p.write_text(json.dumps({"url": "tapo://demo:SYNTHETIC_ONLY@192.0.2.10/"}))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main([str(p)]), 1)
            self.assertIn("uri-credentials", out.getvalue())
            for secret in ("SYNTHETIC_ONLY", "192.0.2.10", "synthetic-private-name"):
                self.assertNotIn(secret, out.getvalue())
