import unittest
from unittest.mock import patch

from iot_fixturekit import FixtureError, project

BOOL = {"type": "boolean"}
INT = {"type": "integer", "min": -360, "max": 360}


class OptionalFieldsTests(unittest.TestCase):
    def rule(self):
        return {"type": "object", "fields": {"enabled": BOOL},
                "optional_fields": {"degrees": INT}}

    def test_absent_optional_omitted(self):
        self.assertEqual(project({"enabled": True, "private": "SYNTHETIC"}, self.rule()),
                         {"enabled": True})

    def test_present_optional_validated_and_kept(self):
        self.assertEqual(project({"enabled": False, "degrees": 0}, self.rule()),
                         {"enabled": False, "degrees": 0})

    def test_required_still_required(self):
        with self.assertRaises(FixtureError):
            project({"degrees": 1}, self.rule())

    def test_present_invalid_not_silently_dropped(self):
        for value in (None, "15", True, 361, {}):
            with self.subTest(value=value), self.assertRaises(FixtureError):
                project({"enabled": True, "degrees": value}, self.rule())

    def test_optional_rule_validated_even_when_absent(self):
        with self.assertRaises(FixtureError):
            project({}, {"type": "object", "fields": {},
                         "optional_fields": {"x": {"type": "string"}}})

    def test_overlap_rejected(self):
        with self.assertRaises(FixtureError):
            project({"enabled": True}, {"type": "object", "fields": {"enabled": BOOL},
                                       "optional_fields": {"enabled": BOOL}})

    def test_invalid_optional_mapping(self):
        for optional in (None, [], {1: BOOL}):
            with self.subTest(optional=optional), self.assertRaises(FixtureError):
                project({}, {"type": "object", "fields": {}, "optional_fields": optional})

    def test_nested_mixed_array(self):
        policy = {"type": "array", "items": {"type": "object", "fields": {"enabled": BOOL},
                    "optional_fields": {"params": {"type": "object", "fields": {},
                        "optional_fields": {"degrees": INT}}}}}
        source = [{"enabled": True}, {"enabled": False, "params": {"degrees": -30,
                   "note": "SYNTHETIC"}}, {"enabled": True, "params": {}}]
        self.assertEqual(project(source, policy), [{"enabled": True},
                         {"enabled": False, "params": {"degrees": -30}},
                         {"enabled": True, "params": {}}])

    def test_optional_policy_budget(self):
        with self.assertRaises(FixtureError):
            project({}, {"type": "object", "fields": {"required": BOOL},
                         "optional_fields": {str(i): BOOL for i in range(9999)}})

    def test_optional_output_budget(self):
        with patch("iot_fixturekit.core.MAX_PROJECT_NODES", 2):
            self.assertEqual(project({"enabled": True}, self.rule()), {"enabled": True})
            with self.assertRaises(FixtureError):
                project({"enabled": True, "degrees": 2}, self.rule())

    def test_empty_array_rejects_bad_optional_child(self):
        with self.assertRaises(FixtureError):
            project([], {"type": "array", "items": {"type": "object", "fields": {},
                         "optional_fields": {"x": {"type": "number"}}}})
