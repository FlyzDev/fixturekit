import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import audit_json, main
from iot_fixturekit.cli import read_json
from iot_fixturekit.core import FixtureError, project
from iot_fixturekit.tuya import convert_diagnostics


class InputHardeningTests(unittest.TestCase):
    def test_numeric_overflow_rejected_at_parse(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "fixture.json"
            path.write_text('{"temperature":1e999}')
            with self.assertRaises(FixtureError):
                read_json(path)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([str(path)]), 2)
            self.assertIn("unreadable-or-invalid", output.getvalue())

    def test_api_rejects_nonfinite(self):
        for value in (float("inf"), float("-inf"), float("nan")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit_json({"value": value})

    def test_cyclic_structure_is_bounded(self):
        data = []
        data.append(data)
        with self.assertRaises(ValueError):
            audit_json(data)

    def test_deep_structure_rejected(self):
        value = True
        for _ in range(70):
            value = [value]
        with self.assertRaises(ValueError):
            audit_json(value)

    def test_wide_structure_rejected(self):
        with self.assertRaises(ValueError):
            audit_json([None] * 200001)

    def test_non_json_types_rejected(self):
        for value in ({1: True}, {"value": object()}, {"value": (1, 2)}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                audit_json(value)

    def test_unpaired_surrogate_rejected(self):
        with self.assertRaises(ValueError):
            audit_json({"value": chr(0xD800)})
        with self.assertRaises(ValueError):
            convert_diagnostics({"data": {"category": "cz", "product_id": "Demo",
                                           "status": {"label": chr(0xD800)}}})

    def test_invalid_rule_type_uses_documented_error(self):
        with self.assertRaises(FixtureError):
            project(True, {"type": []})

    def test_valid_shared_subtree_is_not_cycle(self):
        shared = {"power": 3.5}
        self.assertEqual(audit_json({"one": shared, "two": shared}), [])
