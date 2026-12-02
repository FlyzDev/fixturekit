"""Synthetic representation drift through python-kasa's real energy getters."""
from copy import deepcopy
from importlib.metadata import version
import math
import unittest

from kasa.emeterstatus import EmeterStatus
from examples.diff.compare import compare_synthetic
from iot_fixturekit import build_fixture, FixtureError
from iot_fixturekit.audit import audit_json

LEGACY = {"power": 12.5, "voltage": 230.0, "current": 0.054, "total": 1.25}
SCALED = {"power_mw": 12500, "voltage_mv": 230000, "current_ma": 54, "total_wh": 1250}
BOUNDS = {"power": (0, 100000), "voltage": (0, 1000), "current": (0, 1000), "total": (0, 1000000)}
FIELDS = tuple(BOUNDS)


def read_measurements(payload):
    """Classify actual getter outcomes, not connection/device safety."""
    meter = EmeterStatus(deepcopy(payload))
    try:
        values = {name: getattr(meter, name) for name in FIELDS}
    except (TypeError, ValueError, KeyError, OverflowError):
        return "error", None
    if any(value is not None and (type(value) not in (int, float) or not math.isfinite(value))
           for value in values.values()):
        return "invalid", None
    return "normalized", values


def project(values):
    policy = {"type": "object", "fields": {
        name: {"type": "number", "min": low, "max": high}
        for name, (low, high) in BOUNDS.items()
    }}
    fixture = build_fixture(values, policy, profile="kasa")
    if audit_json(fixture, profile="kasa"):
        raise RuntimeError("unexpected audit finding")
    return fixture["data"]


class KasaComparisonTests(unittest.TestCase):
    def setUp(self):
        self.assertEqual(version("python-kasa"), "0.13.0")
        self.assertEqual(read_measurements(LEGACY), ("normalized", LEGACY))
        self.assertEqual(project(LEGACY), LEGACY)

    def check(self, baseline, changed, differences, outcome, *, values=None, policy_accepts=True):
        before, after = deepcopy(baseline), deepcopy(changed)
        self.assertEqual(compare_synthetic(baseline, changed), differences)
        status, observed = read_measurements(changed)
        self.assertEqual(status, outcome)
        if status == "normalized":
            self.assertEqual(observed, values)
            if policy_accepts:
                self.assertEqual(project(observed), values)
            else:
                with self.assertRaises(FixtureError):
                    project(observed)
        else:
            self.assertIsNone(observed)
        self.assertEqual(baseline, before)
        self.assertEqual(changed, after)

    def test_unit_rename_equivalent(self):
        self.check(LEGACY, SCALED, {"dictionary_item_added": 4, "dictionary_item_removed": 4},
                   "normalized", values=LEGACY)

    def test_same_units_measurement_change(self):
        self.check(LEGACY, {**LEGACY, "power": 25.0}, {"values_changed": 1},
                   "normalized", values={**LEGACY, "power": 25.0})

    def test_scaled_measurement_change(self):
        self.check(SCALED, {**SCALED, "power_mw": 25000}, {"values_changed": 1},
                   "normalized", values={**LEGACY, "power": 25.0})

    def test_integer_float_equivalent(self):
        self.check(LEGACY, {**LEGACY, "voltage": 230}, {"type_changes": 1},
                   "normalized", values={**LEGACY, "voltage": 230})

    def test_missing_current(self):
        changed = {key: value for key, value in LEGACY.items() if key != "current"}
        self.check(LEGACY, changed, {"dictionary_item_removed": 1},
                   "normalized", values={**LEGACY, "current": None}, policy_accepts=False)

    def test_null_scaled_current(self):
        self.check(SCALED, {**SCALED, "current_ma": None}, {"type_changes": 1},
                   "normalized", values={**LEGACY, "current": None}, policy_accepts=False)

    def test_legacy_string_returned_unvalidated(self):
        self.check(LEGACY, {**LEGACY, "power": "12.5"}, {"type_changes": 1}, "invalid")

    def test_scaled_string_conversion_error(self):
        self.check(SCALED, {**SCALED, "power_mw": "12500"}, {"type_changes": 1}, "error")

    def test_legacy_bool_returned_unvalidated(self):
        self.check(LEGACY, {**LEGACY, "power": True}, {"type_changes": 1}, "invalid")

    def test_out_of_policy_measurement(self):
        self.check(LEGACY, {**LEGACY, "power": -1.0}, {"values_changed": 1},
                   "normalized", values={**LEGACY, "power": -1.0}, policy_accepts=False)

    def test_unknown_field_ignored(self):
        self.check(LEGACY, {**LEGACY, "synthetic_extra": True}, {"dictionary_item_added": 1},
                   "normalized", values=LEGACY)

    def test_conflicting_units_prefer_direct_key(self):
        self.check(SCALED, {**SCALED, "power": 99.0}, {"dictionary_item_added": 1},
                   "normalized", values={**LEGACY, "power": 99.0})


if __name__ == "__main__":
    unittest.main()
