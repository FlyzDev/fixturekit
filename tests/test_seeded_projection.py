"""Bounded seeded projection contracts using synthetic data only."""
from copy import deepcopy
import random
import unittest

from iot_fixturekit import FixtureError, build_fixture, project
from iot_fixturekit.cli import serialize_fixture

RULE = {
    "type": "object",
    "fields": {
        "enabled": {"type": "boolean"},
        "readings": {"type": "array", "max_items": 8, "items": {
            "type": "object", "fields": {
                "value": {"type": "number", "min": -100, "max": 100},
                "state": {"type": "enum", "values": ["ready", "idle"]},
            },
            "optional_fields": {"count": {"type": "integer", "min": 0, "max": 9}},
        }},
    },
}


def sample(rng):
    expected = {"enabled": rng.choice((True, False)), "readings": []}
    for _ in range(rng.randrange(9)):
        row = {"value": rng.randint(-1000, 1000) / 10,
               "state": rng.choice(("ready", "idle"))}
        if rng.choice((True, False)):
            row["count"] = rng.randrange(10)
        expected["readings"].append(row)
    source = deepcopy(expected)
    source["ignored"] = "SYNTHETIC-IGNORED"
    for row in source["readings"]:
        row["extra"] = {"opaque": "SYNTHETIC-IGNORED"}
    return source, expected


class SeededProjectionTests(unittest.TestCase):
    def test_projection_determinism_selection_and_nonmutation(self):
        rng = random.Random(20261202)
        policy = deepcopy(RULE)
        for index in range(256):
            with self.subTest(index=index):
                source, expected = sample(rng)
                original = deepcopy(source)
                output = build_fixture(source, policy, profile="synthetic")
                self.assertEqual(output["data"], expected)
                self.assertEqual(source, original)
                self.assertEqual(policy, RULE)
                self.assertEqual(project(expected, policy), expected)
                reversed_source = dict(reversed(list(source.items())))
                reversed_source["readings"] = [
                    dict(reversed(list(row.items()))) for row in source["readings"]
                ]
                self.assertEqual(serialize_fixture(output), serialize_fixture(
                    build_fixture(reversed_source, policy, profile="synthetic")))
                self.assertNotIn("SYNTHETIC-IGNORED", serialize_fixture(output))

    def test_invalid_selected_fields_never_silently_coerce(self):
        rng = random.Random(20261203)
        for index in range(128):
            source, _ = sample(rng)
            if not source["readings"]:
                source["readings"] = [{"value": 0, "state": "idle"}]
            row = source["readings"][rng.randrange(len(source["readings"]))]
            change = index % 4
            if change == 0:
                row["value"] = True
            elif change == 1:
                row["state"] = "unexpected"
            elif change == 2:
                row["count"] = -1
            else:
                del row["value"]
            original = deepcopy(source)
            with self.subTest(index=index), self.assertRaises(FixtureError):
                project(source, RULE)
            self.assertEqual(source, original)
