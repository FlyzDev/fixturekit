import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from iot_fixturekit import FixtureError, project, build_fixture
from iot_fixturekit.cli import main

BOOL = {"type": "boolean"}
ARRAY = {"type": "array", "items": BOOL}


class ProjectionResourceTests(unittest.TestCase):
    def test_large_enum_array_uses_one_compiled_allowlist(self):
        from iot_fixturekit.core import _validate_rule
        options = ["state-" + str(i) for i in range(10000)]
        child = {"type": "enum", "values": options}
        rule = {"type": "array", "items": child, "max_items": 10000}
        compiled = _validate_rule(rule)
        self.assertEqual(compiled, {id(child): frozenset(options)})
        data = [options[-1]] * 10000
        self.assertEqual(project(data, rule), data)
        self.assertEqual(len(options), 10000)
        with self.assertRaisesRegex(FixtureError, "unexpected enum value"):
            project(["other"], rule)

    def test_shared_enum_rules_compile_per_call_without_stale_policy(self):
        child = {"type": "enum", "values": ["on", "on", "off"]}
        rule = {"type": "object", "fields": {"a": child, "b": child}}
        self.assertEqual(project({"a": "on", "b": "off"}, rule), {"a": "on", "b": "off"})
        child["values"][:] = ["off"]
        with self.assertRaises(FixtureError):
            project({"a": "on", "b": "off"}, rule)

    def test_exact_budget(self):
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 4):
            self.assertEqual(project([True, False, True], ARRAY), [True, False, True])
            with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
                project([True] * 4, ARRAY)

    def test_nested_arrays_share_budget(self):
        rule = {"type": "array", "items": ARRAY}
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 6):
            self.assertEqual(project([[True, False], [True]], rule),
                             [[True, False], [True]])
            with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
                project([[True, False], [True, False]], rule)

    def test_objects_share_budget(self):
        rule = {"type": "object", "fields": {"a": ARRAY, "b": BOOL}}
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 4):
            self.assertEqual(project({"a": [True], "b": False}, rule),
                             {"a": [True], "b": False})
            with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
                project({"a": [True, False], "b": False}, rule)

    def test_repeated_reference_counts_each_occurrence(self):
        shared = [True] * 3
        rule = {"type": "array", "items": ARRAY}
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 8):
            with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
                project([shared, shared], rule)
            self.assertEqual(shared, [True] * 3)

    def test_empty_containers_count(self):
        rule = {"type": "array", "items": ARRAY}
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 2):
            self.assertEqual(project([[]], rule), [[]])
            with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
                project([[], []], rule)

    def test_budget_resets_each_call(self):
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 2):
            for _ in range(2):
                self.assertEqual(build_fixture([True], ARRAY, profile="demo")["data"], [True])

    def test_cli_rejects_without_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "data.json"
            policy = Path(directory) / "policy.json"
            data.write_text(json.dumps([True] * 3))
            policy.write_text(json.dumps(ARRAY))
            out, err = io.StringIO(), io.StringIO()
            with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 3):
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                    code = main([str(data), "--policy", str(policy), "--profile", "demo"])
            self.assertEqual(code, 2)
            self.assertEqual(out.getvalue(), "")
            self.assertNotIn(str(data), err.getvalue())

    def test_default_limit_on_bounded_synthetic_input(self):
        # 201 * 1000 leaves exceeds the default budget; memory stays small.
        row = [True] * 1000
        with self.assertRaisesRegex(FixtureError, "projection complexity limit"):
            project([row] * 201, {"type": "array", "items": ARRAY})
