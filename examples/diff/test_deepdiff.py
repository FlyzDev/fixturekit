"""Synthetic comparison-engine evaluation, not a general-purpose diff CLI."""
from copy import deepcopy
import json
import unittest

from deepdiff import DeepDiff
from iot_fixturekit import build_fixture


def compare_synthetic(before, after, max_diffs=10000):
    """Return counts only for small, already-reviewed synthetic examples."""
    result = DeepDiff(
        before, after, verbose_level=1, zip_ordered_iterables=True,
        threshold_to_diff_deeper=0, max_diffs=max_diffs,
        max_passes=1000, multiprocessing=False,
    )
    stats = result.get_stats()
    if stats["MAX DIFF LIMIT REACHED"] or stats["MAX PASS LIMIT REACHED"]:
        raise ValueError("comparison incomplete")
    return {key: len(items) for key, items in sorted(result.items())}


class ComparisonTests(unittest.TestCase):
    def setUp(self):
        policy = {"type": "object", "fields": {
            "temperature": {"type": "number", "min": -50, "max": 100},
            "enabled": {"type": "boolean"},
        }}
        self.before = build_fixture(
            {"temperature": 21.2, "enabled": True, "extra": "demo"},
            policy, profile="synthetic-diff",
        )["data"]

    def test_unchanged(self):
        self.assertEqual(compare_synthetic(self.before, deepcopy(self.before)), {})

    def test_measurement_change(self):
        self.assertEqual(compare_synthetic(self.before, {**self.before, "temperature": 22.2}),
                         {"values_changed": 1})

    def test_type_change(self):
        self.assertEqual(compare_synthetic(self.before, {**self.before, "temperature": "21.2"}),
                         {"type_changes": 1})

    def test_number_representation(self):
        self.assertEqual(compare_synthetic({"temperature": 21}, {"temperature": 21.0}),
                         {"type_changes": 1})

    def test_boolean_vs_integer(self):
        self.assertEqual(compare_synthetic({"enabled": True}, {"enabled": 1}),
                         {"type_changes": 1})

    def test_added_subtree(self):
        self.assertEqual(compare_synthetic({}, {"new": {"a": 1, "b": 2}}),
                         {"dictionary_item_added": 1})

    def test_removed_field(self):
        self.assertEqual(compare_synthetic(self.before, {"enabled": True}),
                         {"dictionary_item_removed": 1})

    def test_array_order(self):
        self.assertEqual(compare_synthetic([1, "demo"], ["demo", 1]),
                         {"type_changes": 2})

    def test_no_source_values_or_paths_in_returned_summary(self):
        result = compare_synthetic({"demo-field": "old-demo"}, {"demo-field": "new-demo"})
        self.assertEqual(result, {"values_changed": 1})
        for text in ("demo-field", "old-demo", "new-demo"):
            self.assertNotIn(text, json.dumps(result))

    def test_incomplete_report_is_not_success(self):
        with self.assertRaisesRegex(ValueError, "comparison incomplete"):
            compare_synthetic(list(range(20)), list(range(20, 40)), max_diffs=2)

    def test_input_not_mutated(self):
        before = deepcopy(self.before)
        after = {**before, "temperature": 22.2}
        before_copy, after_copy = deepcopy(before), deepcopy(after)
        compare_synthetic(before, after)
        self.assertEqual((before, after), (before_copy, after_copy))
