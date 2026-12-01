import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_file


class FileAuditTests(unittest.TestCase):
    def test_json_and_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            path.write_text('{"password":"DEMO_VALUE"}')
            self.assertEqual({f.rule for f in audit_file(path)}, {"sensitive-field"})
            path = Path(directory) / "fixture.xml"
            path.write_text("<email>demo@demo.test</email>")
            self.assertEqual({f.rule for f in audit_file(path)}, {"email"})

    def test_profile_not_allowed_for_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.txt"
            path.write_text("demo")
            with self.assertRaises(ValueError):
                audit_file(path, "tuya")
