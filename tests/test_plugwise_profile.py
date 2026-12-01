import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_file, audit_json, main
from iot_fixturekit.plugwise import EXPECTED


class PlugwiseTests(unittest.TestCase):
    def check(self, text, suffix=".xml", **kwargs):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / ("fixture" + suffix)
            path.write_text(text, encoding="utf-8")
            return {f.rule for f in audit_file(path, "plugwise", **kwargs)}

    def test_documented_placeholders(self):
        for key, values in EXPECTED.items():
            for value in values:
                with self.subTest(key=key, value=value):
                    self.assertEqual(self.check(f"<root><{key}>{value}</{key}></root>"), set())

    def test_wrong_values_rejected(self):
        for key in EXPECTED:
            with self.subTest(key=key):
                self.assertEqual(self.check(f"<root><{key}>SYNTHETIC</{key}></root>"),
                                 {"plugwise-unmasked-field"})

    def test_namespace_and_entities(self):
        self.assertEqual(self.check('<root xmlns="urn:demo"><short_id>abcdefgh&#120;</short_id></root>'),
                         {"plugwise-unmasked-field"})

    def test_nested_target_rejected(self):
        self.assertEqual(self.check("<root><short_id>abcdefgh<x/></short_id></root>"),
                         {"plugwise-unmasked-field"})

    def test_generic_mac_still_applies(self):
        self.assertEqual(self.check("<root><mac>02:00:00:00:00:01</mac></root>"), {"mac"})

    def test_malformed_and_dtd_rejected(self):
        for text in ("<root>", '<!DOCTYPE r [<!ENTITY demo "x">]><r>&demo;</r>',
                     '<!DOCTYPE r SYSTEM "file:///not-read"><r/>'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.check(text)

    def test_depth_limit(self):
        with self.assertRaises(ValueError):
            self.check("<x>" * 65 + "</x>" * 65)

    def test_element_count_limit(self):
        with self.assertRaisesRegex(ValueError, "XML complexity limit"):
            self.check("<root>" + "<x/>" * 200000 + "</root>")

    def test_input_size_limit(self):
        with self.assertRaisesRegex(ValueError, "size limit"):
            self.check("<root>" + " " * (8 * 1024 * 1024) + "</root>")

    def test_json_and_policy_rejected(self):
        with self.assertRaises(ValueError):
            self.check("{}", suffix=".json")
        with self.assertRaises(ValueError):
            audit_json({}, "plugwise")
        with self.assertRaises(ValueError):
            self.check("<root/>", policy={})

    def test_cli_no_values_or_paths(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "private-fixture.xml"
            path.write_text("<root><short_id>SYNTHETIC</short_id></root>")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                self.assertEqual(main(["--profile", "plugwise", str(path)]), 1)
            self.assertIn("plugwise-unmasked-field", out.getvalue())
            self.assertNotIn("SYNTHETIC", out.getvalue())
            self.assertNotIn("private-fixture", out.getvalue())
