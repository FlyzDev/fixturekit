import json
from pathlib import Path
import unittest

from iot_fixturekit import FixtureError
from scenario_contract import load_scenario


class FrozenContractTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(Path(__file__).with_name("climate-frozen.json").read_text())
        self.scenario = load_scenario(self.raw)

    def states(self, *values):
        return [self.scenario.snapshot("available", value) for value in values]

    def test_valid_frozen_recovery(self):
        self.scenario.verify_timeline(self.states(20, 20, 24))

    def test_reading_must_remain_frozen(self):
        with self.assertRaises(FixtureError):
            self.scenario.verify_timeline(self.states(20, 21, 24))

    def test_reading_must_recover(self):
        with self.assertRaises(FixtureError):
            self.scenario.verify_timeline(self.states(20, 20, 20))

    def test_unavailable_is_not_frozen(self):
        with self.assertRaises(FixtureError):
            self.scenario.verify_timeline([self.states(20)[0],
                self.scenario.snapshot("unavailable"), self.states(24)[0]])

    def test_manifest_bounds_and_exact_timeline(self):
        for change in ({"duration_s": 29}, {"duration_s": 121},
                       {"temperature_max": 19}, {"kind": []},
                       {"expected_statuses": ["available", "unavailable", "available"]}):
            with self.subTest(change=change), self.assertRaises(FixtureError):
                load_scenario({**self.raw, **change})
