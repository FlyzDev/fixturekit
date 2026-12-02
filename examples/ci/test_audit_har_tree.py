"""Exercise HAR-only selection and aggregate output with installed Alpha 10."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

import audit_har_tree


class HarTreeTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, name, value):
        document = {"log": {"entries": [{"response": {"cookies": [
            {"name": "demo", "value": value}]}}]}}
        (self.root / name).write_text(json.dumps(document), encoding="utf-8")

    def run_tree(self, *args):
        output = io.StringIO()
        with redirect_stdout(output):
            code = audit_har_tree.main([str(self.root), *args])
        return code, json.loads(output.getvalue())

    def test_mixed_case_and_other_format_excluded(self):
        self.write("clean.HAR", "<redacted>")
        self.write("ignored.json", "DEMO_VALUE")
        code, report = self.run_tree()
        self.assertEqual((code, report["files"], report["clean"]), (0, 1, 1))
        self.write("finding.Har", "DEMO_VALUE")
        code, report = self.run_tree()
        self.assertEqual(code, 1)
        self.assertEqual(report["files_by_rule"], {"har-unmasked-cookie": 1})
        self.assertNotIn("DEMO_VALUE", json.dumps(report))
        self.assertNotIn("finding.Har", json.dumps(report))

    def test_invalid_precedes_finding_and_junit(self):
        self.write("finding.har", "DEMO_VALUE")
        (self.root / "bad.har").write_text('{"log":{"entries":null}}')
        target = self.root / "report.xml"
        code, report = self.run_tree("--junit", str(target))
        self.assertEqual((code, report["invalid"], report["with_findings"]), (2, 1, 1))
        suite = ET.parse(target).getroot()
        self.assertEqual((suite.attrib["failures"], suite.attrib["errors"]), ("1", "1"))
        self.assertNotIn("finding.har", target.read_text())
        self.assertNotIn("DEMO_VALUE", target.read_text())

    def test_empty_selection(self):
        self.write("ignored.json", "DEMO_VALUE")
        self.assertEqual(self.run_tree()[0], 2)

    def test_version_mismatch_fails_closed(self):
        self.write("clean.har", "<redacted>")
        with patch.object(audit_har_tree, "version", return_value="0.1.0a9"):
            self.assertEqual(self.run_tree(), (2, {"schema_version": 1,
                "profile": "generic", "status": "error", "error": "unsupported-har-audit-version"}))


if __name__ == "__main__":
    unittest.main()
