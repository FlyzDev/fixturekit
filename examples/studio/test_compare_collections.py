from contextlib import redirect_stderr
import io
from pathlib import Path
import shutil
import tempfile
import unittest

from examples.studio.compare_collections import compare, main, markdown, transition

DOCS = Path(__file__).resolve().parents[2] / "docs"
PASS = DOCS / "studio-demo"
FAIL = DOCS / "studio-attention-demo"


class ComparisonTests(unittest.TestCase):
    def test_regression_and_setup_error_separate(self):
        result = compare(PASS, FAIL)
        climate, frozen, cosa, kasa = result["reports"]
        self.assertEqual(climate["change"], "new-error")
        self.assertEqual([x["change"] for x in climate["observations"]],
                         ["new-error", "not-comparable", "not-comparable", "not-comparable"])
        self.assertEqual(cosa["change"], "regression")
        self.assertEqual(cosa["observations"], [
            {"id": "measurement-change", "before": "pass", "after": "fail", "change": "regression"}])
        self.assertFalse(frozen["report_data_changed"])
        self.assertFalse(kasa["report_data_changed"])
        self.assertIn("no verified chronology or execution provenance", markdown(result))
        self.assertNotIn(str(DOCS), markdown(result))

    def test_reverse_and_identical(self):
        result = compare(FAIL, PASS)
        self.assertEqual(result["reports"][0]["change"], "execution-recovered")
        self.assertEqual(result["reports"][2]["change"], "recovery")
        self.assertTrue(all(r["change"] == "unchanged" and not r["report_data_changed"]
                            for r in compare(PASS, PASS)["reports"]))
        self.assertEqual(transition("error", "fail"), "failure-after-error")
        self.assertEqual(transition("not-run", "pass"), "not-comparable")

    def test_different_scope_and_tamper_refused(self):
        with self.assertRaises(ValueError):
            compare(PASS, DOCS / "studio-extended-demo")
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "private"
            shutil.copytree(PASS, root)
            with (root / "dashboard.html").open("ab") as f:
                f.write(b"tamper")
            target = Path(tmp) / "output.md"
            with redirect_stderr(io.StringIO()) as err:
                self.assertEqual(main([str(PASS), str(root), "--output", str(target)]), 2)
            self.assertFalse(target.exists())
            self.assertNotIn(tmp, err.getvalue())

    def test_exclusive_output_and_nonpassing_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "comparison.json"
            args = [str(PASS), str(FAIL), "--format", "json", "--output", str(output)]
            self.assertEqual(main(args), 0)
            original = output.read_bytes()
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(args), 2)
            self.assertEqual(output.read_bytes(), original)
