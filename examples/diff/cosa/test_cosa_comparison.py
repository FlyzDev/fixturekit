"""Compare synthetic fixture drift against the real Cosa endpoint parser."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from custom_components.cosa_v2 import api
from examples.diff.compare import compare_synthetic
from iot_fixturekit import build_fixture, FixtureError
from iot_fixturekit.audit import audit_json


class CosaComparisonTests(unittest.TestCase):
    def setUp(self):
        root = Path(api.__file__).resolve().parents[2]
        self.policy = json.loads(
            (root / "tests/fixture_sources/cosa-endpoint-policy.json").read_text()
        )
        self.baseline = json.loads(
            (root / "tests/fixtures/cosa-endpoint.json").read_text()
        )["data"]
        self.assertEqual(api.parse_endpoint(self.baseline, "endpoint-test-1").room_temperature, 21.2)
        self.assertEqual(self.project(self.baseline), self.baseline)

    def project(self, value):
        fixture = build_fixture(value, self.policy, profile="cosa")
        self.assertFalse(audit_json(fixture))
        return fixture["data"]

    def compare_case(self, field, expected, *, value=None, remove=False,
                     parser_accepts=True, policy_accepts=True,
                     snapshot_field=None, snapshot_value=None):
        changed = deepcopy(self.baseline)
        if remove:
            del changed["endpoint"][field]
        else:
            changed["endpoint"][field] = value
        before = deepcopy(changed)
        self.assertEqual(compare_synthetic(self.baseline, changed), expected)
        if parser_accepts:
            snapshot = api.parse_endpoint(changed, "endpoint-test-1")
            if snapshot_field:
                self.assertEqual(getattr(snapshot, snapshot_field), snapshot_value)
        else:
            with self.assertRaises(api.CosaPayloadError):
                api.parse_endpoint(changed, "endpoint-test-1")
        if policy_accepts:
            self.project(changed)
        else:
            with self.assertRaises(FixtureError):
                self.project(changed)
        self.assertEqual(changed, before)

    def test_same_type_measurement(self):
        self.compare_case("temperature", {"values_changed": 1}, value=22.2,
                          snapshot_field="room_temperature", snapshot_value=22.2)

    def test_integer_float_representation(self):
        self.compare_case("humidity", {"type_changes": 1}, value=45.0,
                          snapshot_field="humidity", snapshot_value=45.0)

    def test_string_temperature_rejected(self):
        self.compare_case("temperature", {"type_changes": 1}, value="21.2",
                          parser_accepts=False, policy_accepts=False)

    def test_boolean_temperature_rejected(self):
        self.compare_case("temperature", {"type_changes": 1}, value=True,
                          parser_accepts=False, policy_accepts=False)

    def test_missing_required_temperature(self):
        self.compare_case("temperature", {"dictionary_item_removed": 1}, remove=True,
                          parser_accepts=False, policy_accepts=False)

    def test_missing_optional_humidity(self):
        self.compare_case("humidity", {"dictionary_item_removed": 1}, remove=True,
                          policy_accepts=False, snapshot_field="humidity", snapshot_value=None)

    def test_null_optional_humidity(self):
        self.compare_case("humidity", {"type_changes": 1}, value=None,
                          policy_accepts=False, snapshot_field="humidity", snapshot_value=None)

    def test_separate_optional_humidity_fixture_preserves_parser_behavior(self):
        # Keep the canonical strict policy and historical matrix unchanged.
        policy = deepcopy(self.policy)
        endpoint = policy["fields"]["endpoint"]
        endpoint["optional_fields"] = {"humidity": endpoint["fields"].pop("humidity")}
        for missing in (False, True):
            with self.subTest(missing=missing):
                raw = deepcopy(self.baseline)
                if missing:
                    del raw["endpoint"]["humidity"]
                before = deepcopy(raw)
                generated = build_fixture(raw, policy, profile="cosa")
                self.assertFalse(audit_json(generated))
                self.assertEqual(generated["data"], raw)
                self.assertEqual(raw, before)
                self.assertEqual(api.parse_endpoint(generated["data"], "endpoint-test-1").humidity,
                                 None if missing else 45)

    def test_optional_humidity_does_not_relax_validation(self):
        policy = deepcopy(self.policy)
        endpoint = policy["fields"]["endpoint"]
        endpoint["optional_fields"] = {"humidity": endpoint["fields"].pop("humidity")}
        for value in (None, True, "45", -1, 101):
            with self.subTest(value=value):
                raw = deepcopy(self.baseline)
                raw["endpoint"]["humidity"] = value
                with self.assertRaises(FixtureError):
                    build_fixture(raw, policy, profile="cosa")
        raw = deepcopy(self.baseline)
        del raw["endpoint"]["temperature"]
        with self.assertRaises(FixtureError):
            build_fixture(raw, policy, profile="cosa")
        with self.assertRaises(api.CosaPayloadError):
            api.parse_endpoint(raw, "endpoint-test-1")

    def test_unknown_mode_accepted_by_parser_only(self):
        self.compare_case("mode", {"values_changed": 1}, value="synthetic-mode",
                          policy_accepts=False, snapshot_field="mode", snapshot_value="synthetic-mode")

    def test_mode_type_rejected(self):
        self.compare_case("mode", {"type_changes": 1}, value=123,
                          parser_accepts=False, policy_accepts=False)

    def test_wrong_identity_rejected(self):
        self.compare_case("id", {"values_changed": 1}, value="endpoint-test-2",
                          parser_accepts=False, policy_accepts=False)

    def test_out_of_policy_range(self):
        self.compare_case("temperature", {"values_changed": 1}, value=100.0,
                          policy_accepts=False, snapshot_field="room_temperature", snapshot_value=100.0)

    def test_extra_field_ignored_and_projected_out(self):
        self.compare_case("synthetic_extra", {"dictionary_item_added": 1}, value={"flag": True})
        changed = deepcopy(self.baseline)
        changed["endpoint"]["synthetic_extra"] = {"flag": True}
        self.assertEqual(self.project(changed), self.baseline)


if __name__ == "__main__":
    unittest.main()
