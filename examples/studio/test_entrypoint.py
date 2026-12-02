from contextlib import redirect_stdout, redirect_stderr
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from examples.studio.__main__ import COMMANDS, main
from examples.studio.verify_collection import verify

DOCS = Path(__file__).resolve().parents[2] / "docs"


class EntrypointTests(unittest.TestCase):
    def test_help_does_not_dispatch(self):
        with patch("examples.studio.__main__.importlib.import_module") as load:
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main([]), 0)
            load.assert_not_called()
            self.assertIn("Start with:", stdout.getvalue())
            for name in COMMANDS:
                self.assertIn(name, stdout.getvalue())

    def test_fixed_dispatch_and_exit_codes(self):
        for name, (module, prefix, _) in COMMANDS.items():
            with self.subTest(command=name), patch(
                    "examples.studio.__main__.importlib.import_module") as load:
                load.return_value.main.return_value = 2
                self.assertEqual(main([name, "--help"]), 2)
                load.assert_called_once_with("." + module, "examples.studio")
                load.return_value.main.assert_called_once_with(prefix + ["--help"])

    def test_unknown_and_ambiguous_command(self):
        with patch("examples.studio.__main__.importlib.import_module") as load:
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(["arbitrary-module"]), 2)
                self.assertEqual(main(["run", "--check"]), 2)
                self.assertEqual(main(["run", "--chec"]), 2)
            load.assert_not_called()

    def test_offline_demo_verify_and_history_flow(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            demo = root / "demo"
            history = root / "history"
            output = root / "comparison.html"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["demo", "--output-dir", str(demo)]), 0)
                self.assertEqual(main(["verify", str(demo)]), 0)
                for name, source in (("baseline", demo), ("current", DOCS / "studio-attention-demo")):
                    self.assertEqual(main(["history", "--history", str(history), "add", name, str(source)]), 0)
                self.assertEqual(main(["history", "--history", str(history), "compare",
                                       "baseline", "current", "--format", "html",
                                       "--output", str(output)]), 0)
            self.assertEqual(verify(demo)["totals"]["passed"], 36)
            self.assertIn("New execution error", output.read_text(encoding="utf-8"))
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["summary", str(demo)]), 0)
            self.assertIn("Collection status: **PASS**", stdout.getvalue())
