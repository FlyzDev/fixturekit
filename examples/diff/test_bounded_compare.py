import unittest
from unittest.mock import patch

import compare


class BoundedComparisonTests(unittest.TestCase):
    def reject_before_engine(self, value):
        with patch.object(compare, "DeepDiff") as engine:
            with self.assertRaises(ValueError):
                compare.compare_synthetic(value, {})
            engine.assert_not_called()

    def test_non_json_types(self):
        for value in ({1: "demo"}, {("demo",): 1}, (1, 2), {1, 2},
                      b"demo", object(), {"nested": [object()]}):
            with self.subTest(kind=type(value)):
                self.reject_before_engine(value)

    def test_nonfinite_numbers(self):
        for value in (float("nan"), float("inf"), -float("inf")):
            with self.subTest(value=value):
                self.reject_before_engine({"number": value})

    def test_depth_and_cycles(self):
        nested = None
        for _ in range(compare.MAX_DEPTH + 1):
            nested = [nested]
        self.reject_before_engine(nested)
        cycle = []
        cycle.append(cycle)
        self.reject_before_engine(cycle)

    def test_node_budget_counts_keys(self):
        with patch.object(compare, "MAX_NODES", 4):
            self.reject_before_engine({"a": 1, "b": 2})
            compare.validate_snapshot({"a": 1})

    def test_wide_container_rejected(self):
        self.reject_before_engine([None] * (compare.MAX_NODES + 1))

    def test_string_budget_and_invalid_unicode(self):
        for value in ("a" * (compare.MAX_STRING + 1), chr(0xD800)):
            self.reject_before_engine(value)
            self.reject_before_engine({value: None})

    def test_aggregate_utf8_budget(self):
        with patch.object(compare, "MAX_TEXT_BYTES", 5):
            self.reject_before_engine(["é", "éé"])
            compare.validate_snapshot(["é", "é"])

    def test_integer_budget(self):
        self.reject_before_engine(1 << compare.MAX_INT_BITS)
        compare.validate_snapshot((1 << compare.MAX_INT_BITS) - 1)

    def test_after_snapshot_validated_too(self):
        with patch.object(compare, "DeepDiff") as engine:
            with self.assertRaises(ValueError):
                compare.compare_synthetic({}, {"invalid": float("inf")})
            engine.assert_not_called()

    def test_invalid_engine_budget(self):
        for value in (True, 0, -1, 1.5, compare.MAX_DIFFS + 1):
            with self.subTest(value=value), patch.object(compare, "DeepDiff") as engine:
                with self.assertRaises(ValueError):
                    compare.compare_synthetic({}, {}, max_diffs=value)
                engine.assert_not_called()

    def test_array_add_remove(self):
        self.assertEqual(compare.compare_synthetic([1], [1, 2]),
                         {"iterable_item_added": 1})
        self.assertEqual(compare.compare_synthetic([1, 2], [1]),
                         {"iterable_item_removed": 1})

    def test_unknown_engine_category_rejected(self):
        class UnknownResult(dict):
            def get_stats(self):
                return {"MAX DIFF LIMIT REACHED": False,
                        "MAX PASS LIMIT REACHED": False}
        with patch.object(compare, "DeepDiff", return_value=UnknownResult(unexpected=[1])):
            with self.assertRaisesRegex(ValueError, "unsupported comparison category"):
                compare.compare_synthetic({}, {})
