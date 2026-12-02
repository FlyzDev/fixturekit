"""Structural dashboard checks; not a browser screenshot or layout test."""
from html.parser import HTMLParser
import unittest

from examples.studio.render_report import render_many
from test_render_report import report as climate_report
from test_compatibility_view import report as cosa_report
from test_kasa_view import report as kasa_report


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.links = []
        self.remote = []
        self.tags = []

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        a = dict(attrs)
        if "id" in a:
            self.ids.append(a["id"])
        if tag == "a":
            self.links.append(a.get("href"))
        if any(name in a for name in ("src", "srcset")):
            self.remote.append(tag)


class DashboardLayoutTests(unittest.TestCase):
    def test_navigation_resolves_and_document_is_offline(self):
        reports = [climate_report(), cosa_report(), kasa_report()]
        output = render_many(reports)
        markup = Markup()
        markup.feed(output)
        self.assertEqual(len(markup.ids), len(set(markup.ids)))
        self.assertTrue(all(link and link.startswith("#") and link[1:] in markup.ids
                            for link in markup.links))
        self.assertEqual(markup.tags.count("h1"), 1)
        self.assertFalse(markup.remote)
        self.assertNotIn("script", markup.tags)
        self.assertIn("30</strong><span>Passed", output)
        self.assertEqual(output.count('class="run-card"'), 3)
        self.assertIn("@media print", output)

    def test_attention_is_driven_by_status_not_counts(self):
        failure = climate_report()
        failure["status"] = "fail"
        failure["stages"][-1]["status"] = "fail"
        output = render_many([climate_report(), failure])
        self.assertIn("Needs attention", output)
        self.assertIn("At least one supplied report failed", output)
        self.assertIn("12</strong><span>Passed", output)

    def test_expected_outcomes_on_mismatch(self):
        for report in (cosa_report(), kasa_report()):
            report["cases"][0]["matches_expected"] = False
            report["summary"]["matched"] = 11
            report["status"] = "fail"
            output = render_many([report])
            self.assertIn('class="expected">Expected:', output)
            self.assertIn("MISMATCH", output)
            self.assertIn("At least one supplied report failed", output)

    def test_setup_error_never_described_as_pass(self):
        report = climate_report()
        report.update(status="error", stages=[
            {"name": "environment", "status": "error", "reason": "stage-execution-failed"}])
        output = render_many([report])
        self.assertIn("execution error", output)
        self.assertIn("setup errors may leave cases unexecuted", output)
        self.assertNotIn("All supplied reports passed", output)
