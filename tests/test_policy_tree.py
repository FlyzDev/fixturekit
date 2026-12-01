import unittest

from iot_fixturekit import FixtureError, project


class PolicyTreeTests(unittest.TestCase):
    def test_empty_array_rejects_invalid_child(self):
        for child in (None, {"type": "string"}, {"type": "number"},
                      {"type": "enum", "values": []}, {"type": "boolean", "extra": True}):
            with self.subTest(child=child), self.assertRaises(FixtureError):
                project([], {"type": "array", "items": child})

    def test_empty_array_rejects_nested_invalid_rule(self):
        with self.assertRaises(FixtureError):
            project([], {"type": "array", "items": {"type": "object",
                    "fields": {"power": {"type": "integer", "min": 9, "max": 1}}}})

    def test_valid_empty_array(self):
        self.assertEqual(project([], {"type": "array", "items": {"type": "boolean"}}), [])

    def test_cyclic_policy(self):
        rule = {"type": "array"}
        rule["items"] = rule
        with self.assertRaises(FixtureError):
            project([], rule)

    def test_deep_policy(self):
        rule = {"type": "boolean"}
        for _ in range(65):
            rule = {"type": "array", "items": rule}
        with self.assertRaises(FixtureError):
            project([], rule)

    def test_shared_policy_is_valid(self):
        child = {"type": "boolean"}
        self.assertEqual(project({"a": True, "b": False}, {"type": "object",
                         "fields": {"a": child, "b": child}}), {"a": True, "b": False})

    def test_broad_policy(self):
        with self.assertRaises(FixtureError):
            project({}, {"type": "object", "fields": {
                str(i): {"type": "boolean"} for i in range(10001)}})
