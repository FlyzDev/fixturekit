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
