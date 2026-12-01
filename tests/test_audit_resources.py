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
