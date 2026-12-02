"""Keep the recorded synthetic public demo consistent with the offline viewer."""
from html.parser import HTMLParser
import json
from pathlib import Path
import tempfile
import unittest

from examples.studio.collect_reports import SCOPES, collect

ROOT = Path(__file__).resolve().parents[2] / "docs" / "studio-demo"


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.remote_assets = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a":
            self.links.append(attrs.get("href"))
        if tag == "script" or "src" in attrs or "srcset" in attrs:
            self.remote_assets.append(tag)


class PublicDemoTests(unittest.TestCase):
    def test_exact_recorded_collection(self):
        names = [identity + ".json" for identity in SCOPES["all"]]
        expected = set(names + ["dashboard.html", "manifest.json", "index.html"])
        self.assertEqual({p.name for p in ROOT.iterdir()}, expected)
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "collection"
            manifest = collect([ROOT / name for name in names], target)
            self.assertEqual(manifest["totals"],
                             {"tests": 36, "passed": 36, "failed": 0, "skipped": 0})
            for file in target.iterdir():
                self.assertEqual(file.read_bytes(), (ROOT / file.name).read_bytes())

    def test_demo_navigation_and_snapshot_disclosure(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        parser = Links()
        parser.feed(page)
        self.assertFalse(parser.remote_assets)
        for name in ("dashboard.html", "manifest.json", "cosa.json", "kasa-energy.json",
                     "climate-recovery.json", "climate-frozen.json"):
            self.assertIn(name, parser.links)
            self.assertTrue((ROOT / name).is_file())
        self.assertIn("historical snapshot", page)
        self.assertIn("46842599195", page)
        self.assertIn("2f6b20f", page)
        self.assertIn("36/36", page)
        self.assertIn("studio-demo/", (ROOT.parent / "index.html").read_text())
