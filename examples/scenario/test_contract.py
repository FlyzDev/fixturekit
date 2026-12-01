import json
from pathlib import Path
import unittest

from iot_fixturekit import FixtureError
from scenario_contract import load_scenario


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.raw = json.loads(Path(__file__).with_name("climate-recovery.json").read_text())
        self.scenario = load_scenario(self.raw)

    def test_valid_timeline(self):
        self.scenario.verify_timeline([
            self.scenario.snapshot("available", 21.2),
            self.scenario.snapshot("unavailable"),
            self.scenario.snapshot("available", 22),
        ])

    def test_invalid_manifest(self):
        for change in ({"schema_version": True}, {"schema_version": 2},
                       {"duration_s": 0}, {"duration_s": 121}, {"duration_s": True},
                       {"kind": "custom"}, {"temperature_min": float("nan")},
                       {"temperature_min": 27}, {"temperature_max": True},
                       {"expected_statuses": ["available"]}, {"extra": "demo"}):
            with self.subTest(change=change), self.assertRaises(FixtureError):
                load_scenario({**self.raw, **change})

    def test_invalid_snapshots(self):
        for args in (("available", None), ("unavailable", 21),
                     ("available", 99), ("available", True), ("unknown", None)):
            with self.subTest(args=args), self.assertRaises(FixtureError):
                self.scenario.snapshot(*args)

    def test_wrong_order(self):
        with self.assertRaises(FixtureError):
            self.scenario.verify_timeline([
                {"status": "unavailable"}, {"status": "available", "temperature": 20},
                {"status": "available", "temperature": 21},
            ])

    def test_unexpected_state_field(self):
        with self.assertRaises(FixtureError):
            self.scenario.verify_timeline([
                {"status": "available", "temperature": 20, "extra": 1},
                {"status": "unavailable"}, {"status": "available", "temperature": 21},
            ])
