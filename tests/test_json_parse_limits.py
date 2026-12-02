"""Pre-decode limits and compatibility for the common JSON input path."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr

from iot_fixturekit import FixtureError, project
from iot_fixturekit.audit import main as audit_main
from iot_fixturekit.cli import read_json, main as project_main
from iot_fixturekit.tuya import main as tuya_main


class JsonParseLimitsTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "synthetic-private-name.json"

    def parse(self, raw):
        self.source.write_bytes(raw)
        return read_json(self.source)

    def test_encodings_and_escaped_structural_characters(self):
        value = {"text": 'brackets [{]},: slash \\ quote " and \\"', "ok": True,
                 "unicode": "ş漢字", "array": [1, 2]}
        for enc in ("utf-8", "utf-8-sig", "utf-16", "utf-16-le", "utf-16-be",
                    "utf-32", "utf-32-le", "utf-32-be"):
            with self.subTest(enc=enc), patch("iot_fixturekit.cli.MAX_JSON_SEPARATORS", 8):
                raw = json.dumps(value, ensure_ascii=False).encode(enc)
                self.assertEqual(self.parse(raw), json.loads(raw))
                self.assertEqual(self.parse("1".encode(enc)), 1)

    def test_lexical_depth_and_separator_exact_boundaries(self):
        with patch("iot_fixturekit.cli.MAX_JSON_CONTAINERS", 2), \
             patch("iot_fixturekit.cli.MAX_JSON_SEPARATORS", 2):
            self.assertEqual(self.parse(b"[[1,2,3]]"), [[1, 2, 3]])
            for raw, reason in ((b"[[[0]]]", "nesting"), (b"[1,2,3,4]", "separator"),
                                (b'{"a":1,"b":2}', "separator")):
                with self.subTest(raw=raw), self.assertRaisesRegex(FixtureError, reason):
                    self.parse(raw)
            self.assertEqual(self.parse(json.dumps("[,:{}]" * 100).encode()), "[,:{}]" * 100)

    def test_preflight_rejects_before_decoder(self):
        for raw, reason in ((b"[" * 161 + b"0" + b"]" * 161, "nesting"),
                            (b"[" + b"0," * 400001 + b"0]", "separator")):
            with self.subTest(reason=reason), patch("iot_fixturekit.cli.json.loads") as decoder:
                with self.assertRaisesRegex(FixtureError, reason):
                    self.parse(raw)
                decoder.assert_not_called()

    def test_number_token_limits(self):
        with patch("iot_fixturekit.cli.MAX_NUMBER_CHARS", 8):
            self.assertEqual(self.parse(b"-12345678"), -12345678)
            self.assertEqual(self.parse(b"0.123456"), 0.123456)
            for raw in (b"123456789", b"-123456789", b"0.1234567", b"1e0000000"):
                with self.subTest(raw=raw), self.assertRaisesRegex(FixtureError, "numeric token"):
                    self.parse(raw)
        for raw in (b"1" * 4301, b"0." + b"1" * 4300):
            with self.assertRaisesRegex(FixtureError, "numeric token"):
                self.parse(raw)

    def test_existing_syntax_and_constant_checks_remain(self):
        for raw in (b'{"a":1,"a":2}', b"[NaN]", b"[1e999]",
                    b'["unterminated]', b"[}", b'{"a":1,}', b'"\\q"'):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                self.parse(raw)

    def test_valid_max_depth_policy_wrapper_still_parses(self):
        rule = {"type": "boolean"}
        value = True
        for _ in range(64):
            rule = {"type": "object", "fields": {"x": rule}}
            value = {"x": value}
        self.assertEqual(project(value, self.parse(json.dumps(rule).encode())), value)

    def test_deep_ignored_subtree_rejected_across_cli_entrypoints(self):
        raw = b'{"ok":true,"ignored":' + b"[" * 161 + b"0" + b"]" * 161 + b"}"
        self.source.write_bytes(raw)
        policy = self.root / "policy.json"
        policy.write_text('{"type":"object","fields":{"ok":{"type":"boolean"}}}')
        target = self.root / "candidate"
        target.mkdir()
        for main, args in (
            (project_main, [str(self.source), "--policy", str(policy), "--profile", "demo"]),
            (audit_main, [str(self.source)]),
            (tuya_main, [str(self.source), "--output-dir", str(target)]),
        ):
            out, err = io.StringIO(), io.StringIO()
            with self.subTest(main=main.__module__), redirect_stdout(out), redirect_stderr(err):
                self.assertEqual(main(args), 2)
            self.assertNotIn(str(self.source), out.getvalue() + err.getvalue())
            self.assertNotIn("ignored", out.getvalue() + err.getvalue())
        self.assertEqual(list(target.iterdir()), [])
