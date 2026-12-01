import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from iot_fixturekit.cli import main, serialize_fixture
from iot_fixturekit.core import FixtureError


class ProjectionOutputTests(unittest.TestCase):
    def test_serialization_is_unchanged(self):
        data = {"b": [True, 1, "\u00e7", "\U0001f600"], "a": None}
        self.assertEqual(serialize_fixture(data),
                         json.dumps(data, sort_keys=True, indent=2, allow_nan=False))

    def test_exact_ascii_byte_boundary_includes_newline(self):
        value = "\u00e7"
        expected = json.dumps(value)
        with patch("iot_fixturekit.cli.MAX_OUTPUT_BYTES", len(expected) + 1):
            self.assertEqual(serialize_fixture(value), expected)
        with patch("iot_fixturekit.cli.MAX_OUTPUT_BYTES", len(expected)):
            with self.assertRaisesRegex(FixtureError, "serialized fixture"):
                serialize_fixture(value)

    def test_nested_formatting_counts_towards_limit(self):
        value = {"a": [[True] * 3]}
        expected = json.dumps(value, sort_keys=True, indent=2)
        with patch("iot_fixturekit.cli.MAX_OUTPUT_BYTES", len(expected)):
            with self.assertRaises(FixtureError):
                serialize_fixture(value)

    def test_cli_does_not_emit_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "private-data.json"
            policy = Path(directory) / "policy.json"
            data.write_text(json.dumps(["SYNTHETIC_ONLY"] * 4))
            policy.write_text(json.dumps({"type": "array", "items": {
                "type": "enum", "values": ["SYNTHETIC_ONLY"]}}))
            out, err = io.StringIO(), io.StringIO()
            with patch("iot_fixturekit.cli.MAX_OUTPUT_BYTES", 80):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = main([str(data), "--policy", str(policy), "--profile", "demo"])
            self.assertEqual(code, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn("SYNTHETIC_ONLY", err.getvalue())
            self.assertNotIn(str(data), err.getvalue())

    def test_budget_resets(self):
        with patch("iot_fixturekit.cli.MAX_OUTPUT_BYTES", 5):
            for _ in range(3):
                self.assertEqual(serialize_fixture(True), "true")
