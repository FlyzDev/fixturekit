"""Scoped HAR checks using synthetic fixtures."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_file, main


class HarAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic-fixture.HAR"

    def write(self, request=None, response=None):
        self.path.write_text(json.dumps({"log": {"entries": [
            {"request": request or {}, "response": response or {}}]}}),
            encoding="utf-8")

    def rules(self):
        return {f.rule for f in audit_file(self.path)}

    def test_selected_headers_on_both_sides(self):
        for name in ("Authorization", "PROXY-AUTHORIZATION", "Cookie",
                     "Set-Cookie", "X-API-Key"):
            for side in ("request", "response"):
                with self.subTest(name=name, side=side):
                    self.write(**{side: {"headers": [
                        {"name": name, "value": "DEMO_VALUE"}]}})
                    self.assertEqual(self.rules(), {"har-sensitive-header"})

    def test_cookies_on_both_sides(self):
        for side in ("request", "response"):
            self.write(**{side: {"cookies": [
                {"name": "demo", "value": "DEMO_VALUE"}]}})
            self.assertEqual(self.rules(), {"har-unmasked-cookie"})

    def test_masks_and_ordinary_headers(self):
        for mask in ("", "<redacted>", "**REDACTED**", "__REDACTED__"):
            self.write(request={"headers": [
                {"name": "Authorization", "value": mask},
                {"name": "Accept", "value": "application/json"}],
                "cookies": [{"name": "demo", "value": mask}]})
            self.assertEqual(self.rules(), set())

    def test_nonstring_or_missing_values_are_findings(self):
        for fields in ({"value": None}, {"value": False}, {"value": 7},
                       {"value": []}, {"value": {}}, {}):
            self.write(request={"headers": [
                {"name": "Authorization", **fields}],
                "cookies": [{"name": "demo", **fields}]})
            self.assertEqual(self.rules(),
                             {"har-sensitive-header", "har-unmasked-cookie"})

    def test_malformed_selected_containers_rejected(self):
        for fields in ({"headers": {}}, {"headers": [1]},
                       {"headers": [{"name": 1}]}, {"cookies": None},
                       {"cookies": [1]}):
            with self.subTest(fields=fields):
                self.write(request=fields)
                with self.assertRaises(ValueError):
                    audit_file(self.path)

    def test_malformed_recognized_envelopes_rejected(self):
        for entries in (None, {}, [None], [{"request": None}],
                        [{"response": []}]):
            with self.subTest(entries=entries):
                self.path.write_text(json.dumps({"log": {"entries": entries}}))
                with self.assertRaises(ValueError):
                    audit_file(self.path)

    def test_malformed_record_names_and_ordinary_header_values(self):
        for fields in ({"cookies": [{"value": ""}]},
                       {"cookies": [{"name": 1, "value": ""}]},
                       {"headers": [{"name": "", "value": ""}]},
                       {"headers": [{"name": "Accept"}]},
                       {"headers": [{"name": "Accept", "value": 7}]}):
            with self.subTest(fields=fields):
                self.write(request=fields)
                with self.assertRaises(ValueError):
                    audit_file(self.path)

    def test_malformed_container_cli_fixed_error(self):
        self.write(request={"headers": {"demo": "DEMO_VALUE"}})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(self.path)]), 2)
        self.assertEqual(json.loads(out.getvalue()),
                         {"file_index": 1, "error": "unreadable-or-invalid"})

    def test_multiple_entries_deduplicate_findings(self):
        entry = {"request": {"headers": [
            {"name": "Cookie", "value": "DEMO_VALUE"}]}}
        self.path.write_text(json.dumps({"log": {"entries": [entry, entry]}}))
        self.assertEqual(self.rules(), {"har-sensitive-header"})
        self.assertEqual(len(audit_file(self.path)), 1)

    def test_generic_json_scope_unchanged(self):
        self.write(request={"headers": [
            {"name": "Authorization", "value": "DEMO_VALUE"}]})
        self.path = self.path.rename(self.path.with_suffix(".json"))
        self.assertEqual(self.rules(), set())

    def test_existing_json_findings_preserved(self):
        self.path.write_text('{"password":"DEMO_VALUE"}', encoding="utf-8")
        self.assertEqual(self.rules(), {"sensitive-field"})
        self.write(request={"headers": [
            {"name": "Authorization", "value": "DEMO_VALUE"},
            {"name": "Accept", "value": "demo@demo.test"}]})
        self.assertEqual(self.rules(), {"har-sensitive-header", "email"})

    def test_cli_only_fixed_rules_and_ordinals(self):
        self.write(request={"headers": [
            {"name": "Authorization", "value": "DEMO_VALUE"}]},
            response={"cookies": [{"name": "DEMO_NAME", "value": "DEMO_VALUE"}]})
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(self.path)]), 1)
        self.assertEqual(json.loads(out.getvalue()), {"file_index": 1,
            "findings": [{"line": 0, "rule": "har-sensitive-header"},
                         {"line": 0, "rule": "har-unmasked-cookie"}]})
        for marker in ("DEMO_VALUE", "DEMO_NAME", "synthetic-fixture"):
            self.assertNotIn(marker, out.getvalue())

    def test_invalid_json_still_rejected(self):
        self.path.write_text('{"log":1,"log":2}', encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(main([str(self.path)]), 2)
        self.assertEqual(json.loads(out.getvalue()),
                         {"file_index": 1, "error": "unreadable-or-invalid"})
