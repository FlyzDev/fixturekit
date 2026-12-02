from contextlib import redirect_stderr
from html.parser import HTMLParser
import io
from pathlib import Path
import tempfile
import unittest

from examples.studio.history import add, list_snapshots, main
from examples.studio.history_view import render

DOCS = Path(__file__).resolve().parents[2] / "docs"


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.external = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "form") or any(k in a for k in ("src", "href", "srcset")):
            self.external.append(tag)
        if "id" in a:
            self.ids.append(a["id"])


class HistoryViewTests(unittest.TestCase):
    def test_grouped_verified_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            add(root, "baseline", DOCS / "studio-demo")
            add(root, "current", DOCS / "studio-attention-demo")
            add(root, "extended", DOCS / "studio-extended-demo")
            entries = list_snapshots(root)
            output = Path(tmp) / "history.html"
            self.assertEqual(main(["--history", str(root), "view", "--output", str(output)]), 0)
            text = output.read_text(encoding="utf-8")
            self.assertEqual(text, render(entries))
            self.assertIn("all · 2 snapshots", text)
            self.assertIn("extended · 1 snapshots", text)
            self.assertIn("29/30", text)
            self.assertIn(entries[0]["manifest_sha256"], text)
            self.assertNotIn(tmp, text)
            markup = Markup()
            markup.feed(text)
            self.assertFalse(markup.external)
            self.assertEqual(len(markup.ids), len(set(markup.ids)))
            self.assertIn('role="region" aria-label="all snapshots" tabindex="0"', text)
            original = output.read_bytes()
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["--history", str(root), "view", "--output", str(output)]), 2)
            self.assertEqual(output.read_bytes(), original)

    def test_tamper_refused_before_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "history"
            add(root, "baseline", DOCS / "studio-demo")
            with (root / "baseline" / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            out = Path(tmp) / "index.html"
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main(["--history", str(root), "view", "--output", str(out)]), 2)
            self.assertFalse(out.exists())
            self.assertNotIn(tmp, err.getvalue())

    def test_empty_index(self):
        self.assertIn("No saved snapshots.", render([]))
