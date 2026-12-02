import unittest
from unittest.mock import patch

from iot_fixturekit.audit import audit_json, audit_text


class AuditResourcesTests(unittest.TestCase):
    def test_long_punctuation_without_email(self):
        self.assertEqual(audit_text("." * 100000 + "ordinary"), [])

    def test_long_hyphenated_word_without_token(self):
        self.assertEqual(audit_text("eyJ-ordinary-" * 10000), [])

    def test_email_still_detected_after_separator(self):
        self.assertEqual({f.rule for f in audit_text("contact:demo@demo.test")}, {"email"})

    def test_email_after_plus(self):
        self.assertEqual({f.rule for f in audit_text("demo+test@demo.test")}, {"email"})

    def test_text_size_bound(self):
        with patch("iot_fixturekit.audit.MAX_TEXT_CHARS", 8):
            with self.assertRaises(ValueError):
                audit_text("ordinary text")
            with self.assertRaises(ValueError):
                audit_json({"data": "ordinary text"})

    def test_findings_bound_is_explicit_failure(self):
        with patch("iot_fixturekit.audit.MAX_FINDINGS", 2):
            with self.assertRaises(ValueError):
                audit_text("demo@demo.test\n" * 3)

    def test_multiple_distinct_lines_retained(self):
        result = audit_text("demo@demo.test\nclean\ndemo@demo.test")
        self.assertEqual([(f.rule, f.line) for f in result], [("email", 1), ("email", 3)])

    def test_aggregate_budget_exact_boundary_includes_keys(self):
        with patch("iot_fixturekit.audit.MAX_JSON_TEXT_CHARS", 8):
            self.assertEqual(audit_json({"key": ["abc", "de"]}), [])
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json({"key": ["abc", "def"]})

    def test_aggregate_counts_repeated_reference_and_resets(self):
        shared = {"x": "abcd"}
        with patch("iot_fixturekit.audit.MAX_JSON_TEXT_CHARS", 9):
            for _ in range(2):
                self.assertEqual(audit_json([shared]), [])
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json([shared, shared])

    def test_root_string_and_empty_strings(self):
        with patch("iot_fixturekit.audit.MAX_JSON_TEXT_CHARS", 4):
            self.assertEqual(audit_json("abcd"), [])
            self.assertEqual(audit_json(["", "abcd"]), [])
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json("abcde")

    def test_budget_checked_before_profile_or_lexical_processing(self):
        with patch("iot_fixturekit.audit.MAX_JSON_TEXT_CHARS", 10), \
                patch("iot_fixturekit.audit.KASA_ZERO_MASK") as mask, \
                patch("iot_fixturekit.audit.audit_text") as lexical:
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json({"setup_code": "000000000000"}, "kasa")
            mask.fullmatch.assert_not_called()
            lexical.assert_not_called()

    def test_actual_aggregate_limit_rejects_shared_text_before_full_scan(self):
        # Count occurrences, not distinct Python objects. The input uses only
        # one moderate string and the lexical scanner is mocked to keep the test cheap.
        value = "a" * 65536
        with patch("iot_fixturekit.audit.audit_text", return_value=[]) as scan:
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json([value] * 129)
            scan.assert_not_called()

    def test_streaming_lines_match_splitlines(self):
        from iot_fixturekit.audit import _lines
        import random
        rng = random.Random(154)
        tokens = ["", "ab", " ", "\r", "\n", "\r\n", "\v", "\f",
                  "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029"]
        for _ in range(500):
            value = "".join(rng.choice(tokens) for _ in range(rng.randrange(80)))
            self.assertEqual(list(_lines(value)),
                             [(i, line) for i, line in enumerate(value.splitlines(), 1) if line])

    def test_optimized_scan_matches_original_rules(self):
        from iot_fixturekit.audit import PATTERNS, _safe_match, Finding
        import random
        rng = random.Random(154)
        tokens = ["ordinary", "", " ", "demo@demo.test", "demo@example.invalid",
                  "02:00:00:00:00:01", "00:00:00:00:00:00",
                  "eyJabcdefgh.eyJabcdefgh.abcdefghijklmnop",
                  "-----BEGIN PRIVATE KEY-----",
                  "HTTPS://demo:synthetic@example.invalid/path",
                  "tapo://192.0.2.10", ":", "@", "eyJ", "-----BEGIN ",
                  "\r", "\n", "\r\n", "\v", "\f", "\x1c", "\x1d",
                  "\x1e", "\x85", "\u2028", "\u2029"]
        for _ in range(500):
            text = "".join(rng.choice(tokens) for _ in range(rng.randrange(80)))
            expected = sorted({Finding(rule, line)
                               for line, value in enumerate(text.splitlines(), 1)
                               for rule, pattern in PATTERNS.items()
                               if any(not _safe_match(rule, m.group())
                                      for m in pattern.finditer(value))},
                              key=lambda f: (f.line, f.rule))
            self.assertEqual(audit_text(text), expected)

    def test_dense_clean_lines_keep_late_finding_ordinal(self):
        text = "ab\n" * 100000 + "demo@demo.test"
        result = audit_text(text)
        self.assertEqual([(f.rule, f.line) for f in result], [("email", 100001)])

    def test_markerless_text_does_not_allocate_line_list_or_scan_regex(self):
        with patch("iot_fixturekit.audit._lines") as lines:
            self.assertEqual(audit_text("\n" * 100000 + "ordinary"), [])
            lines.assert_not_called()

    def test_walk_reserves_pending_siblings_at_exact_node_limit(self):
        value = [[True, False], {"x": None}]
        # root + two containers + two list values + object key and value
        with patch("iot_fixturekit.audit.MAX_NODES", 7):
            self.assertEqual(audit_json(value), [])
        with patch("iot_fixturekit.audit.MAX_NODES", 6):
            with self.assertRaisesRegex(ValueError, "complexity limit"):
                audit_json(value)

    def test_walk_checks_all_direct_text_before_scanning(self):
        value = {"first": "abcdef", "last": "demo@demo.test"}
        with patch("iot_fixturekit.audit.MAX_JSON_TEXT_CHARS", 20), \
                patch("iot_fixturekit.audit.audit_text") as scan:
            with self.assertRaisesRegex(ValueError, "text budget"):
                audit_json(value)
            scan.assert_not_called()

    def test_deep_wide_tree_and_exact_path_exception(self):
        value = [None] * 10000 + ["02:00:00:00:00:01"]
        for _ in range(30):
            value = [value]
        policy = {"version": 1, "placeholders": [
            {"path": [0] * 30 + [10000], "rule": "mac",
             "value": "02:00:00:00:00:01"}]}
        self.assertEqual(audit_json(value, policy=policy), [])
        self.assertEqual({f.rule for f in audit_json(value)}, {"mac"})

    def test_walk_depth_limit_and_repeated_occurrence(self):
        with patch("iot_fixturekit.audit.MAX_DEPTH", 2):
            self.assertEqual(audit_json([[True]]), [])
            with self.assertRaisesRegex(ValueError, "complexity limit"):
                audit_json([[[True]]])
        shared = [None, None]
        with patch("iot_fixturekit.audit.MAX_NODES", 6):
            with self.assertRaisesRegex(ValueError, "complexity limit"):
                audit_json([shared, shared])
