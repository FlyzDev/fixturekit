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
        self.regions = []
        self.table_labels = []
        self.column_headers = 0

    def handle_starttag(self, tag, attrs):
        self.tags.append(tag)
        a = dict(attrs)
        if a.get("role") == "region":
            self.regions.append(a)
        if tag == "table":
            self.table_labels.append(a.get("aria-label"))
        if tag == "th" and a.get("scope") == "col":
            self.column_headers += 1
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

    def test_keyboard_regions_and_return_navigation(self):
        output = render_many([climate_report(), climate_report(), cosa_report(), kasa_report()])
        markup = Markup()
        markup.feed(output)
        labels = [region.get("aria-label") for region in markup.regions]
        self.assertEqual(len(labels), 4)
        self.assertEqual(len(set(labels)), 4)
        self.assertEqual(markup.table_labels, labels)
        self.assertTrue(all(markup.table_labels))
        self.assertTrue(all(region.get("tabindex") == "0" for region in markup.regions))
        self.assertEqual(markup.column_headers, 16)
        self.assertEqual(markup.links.count("#top"), 5)
        self.assertIn(".lab-table:focus-visible", output)
        self.assertIn(".table-scroll,.lab-table{overflow:visible}", output)
        single = Markup()
        single.feed(render_many([climate_report()]))
        self.assertEqual(single.links.count("#top"), 1)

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

    def test_fragment_focus_and_scroll_instructions(self):
        output = render_many([climate_report(), cosa_report(), kasa_report()])
        self.assertIn('<main id="top" tabindex="-1" aria-labelledby="overview-title">', output)
        for i in (1, 2, 3):
            self.assertIn(f'id="run-{i}" class="report-section" tabindex="-1" aria-labelledby="run-title-{i}"', output)
            self.assertIn(f'<h2 id="run-title-{i}">', output)
        for i in (2, 3):
            self.assertIn(f'id="scroll-hint-{i}"', output)
            self.assertIn(f'aria-describedby="scroll-hint-{i}"', output)
        self.assertIn('min-height:24px', output)

    def test_print_and_forced_color_rules(self):
        output = render_many([climate_report(), cosa_report(), kasa_report()])
        self.assertIn("@media(forced-colors:active)", output)
        self.assertIn("outline-color:Highlight", output)
        self.assertIn(".report-section{margin-top:14px;padding:12px;break-inside:avoid}", output)
        self.assertIn(".report-section .hero,h2,thead{break-after:avoid}", output)

    def test_attention_lists_errors_first_and_explains_runner_failure(self):
        failed = climate_report()
        failed["status"] = failed["stages"][-1]["status"] = "fail"
        error = climate_report()
        error.update(status="error", stages=[
            {"name": "environment", "status": "error",
             "reason": "stage-execution-failed"}])
        output = render_many([failed, error])
        panel = output.split('<aside class="attention"', 1)[1].split("</aside>", 1)[0]
        self.assertLess(panel.index('href="#run-2"'), panel.index('href="#run-1"'))
        self.assertIn("Environment: stage execution failed", panel)
        self.assertIn("runner failed despite passing recorded checks", panel)
        self.assertIn("Expected rejections that matched", panel)

    def test_single_consumer_mismatch_has_actionable_attention(self):
        report = cosa_report()
        report["cases"][0]["matches_expected"] = False
        report["summary"]["matched"] = 11
        report["status"] = "fail"
        output = render_many([report])
        panel = output.split('<aside class="attention"', 1)[1].split("</aside>", 1)[0]
        self.assertIn("measurement change: expectation mismatch", panel)
        self.assertNotIn("string temperature: expectation mismatch", panel)
        self.assertIn('href="#run-1"', panel)

    def test_network_attention_labels_only_failed_checks(self):
        report = {"schema_version": 1, "scenario": "network-chaos",
                  "status": "error", "cases": [
                      {"id": "latency", "status": "pass"},
                      {"id": "read-timeout", "status": "fail"},
                      {"id": "disconnect", "status": "error"}]}
        output = render_many([report])
        panel = output.split('<aside class="attention"', 1)[1].split("</aside>", 1)[0]
        self.assertIn("Read timeout and recovery: FAIL", panel)
        self.assertIn("Disconnect and recovery: ERROR", panel)
        self.assertNotIn("Latency and recovery", panel)

    def test_suggested_actions_distinguish_failure_types(self):
        failed = climate_report()
        failed["status"] = failed["stages"][-1]["status"] = "fail"
        error = climate_report()
        error.update(status="error", stages=[
            {"name": "environment", "status": "error",
             "reason": "stage-execution-failed"}])
        output = render_many([failed, error])
        panel = output.split('<aside class="attention"', 1)[1].split("</aside>", 1)[0]
        self.assertIn("Check the local setup output", panel)
        self.assertIn("passing recorded checks do not override a failed run", panel)
        self.assertEqual(panel.count("Suggested next step:"), 2)
        self.assertNotIn("Suggested next step:", render_many([climate_report()]))

    def test_incomplete_report_has_distinct_guidance(self):
        error = climate_report()
        error.update(status="error", stages=[
            {"name": "environment", "status": "error",
             "reason": "invalid-or-incomplete-report"}])
        output = render_many([error])
        self.assertIn("do not count missing checks as passing", output)

    def test_consumer_guidance_does_not_recommend_accepting_drift(self):
        report = cosa_report()
        report["cases"][0]["matches_expected"] = False
        report["summary"]["matched"] = 11
        report["status"] = "fail"
        output = render_many([report])
        self.assertIn("change the policy or expectation only after reviewing", output)
