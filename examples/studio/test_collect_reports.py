"""Collection contracts; no optional engines or external I/O."""
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from unittest.mock import patch

from examples.studio import collect_reports
from test_render_report import report as climate_report
from test_compatibility_view import report as cosa_report
from test_kasa_view import report as kasa_report


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.output = self.root / "collection"
        self.data = {
            "climate-recovery": climate_report(),
            "climate-frozen": {**climate_report(), "scenario": "climate-frozen"},
            "cosa": cosa_report(),
            "kasa-energy": kasa_report(),
        }

    def inputs(self, names):
        paths = []
        for name in names:
            path = self.root / (name + ".json")
            path.write_text(json.dumps(self.data[name]), encoding="utf-8")
            paths.append(path)
        return paths

    def test_complete_collection_canonical_order_and_hashes(self):
        paths = self.inputs(tuple(reversed(collect_reports.SCOPES["all"])))
        originals = [path.read_bytes() for path in paths]
        manifest = collect_reports.collect(paths, self.output)
        self.assertEqual(manifest["status"], "pass")
        self.assertEqual(manifest["totals"], {"tests": 36, "passed": 36, "failed": 0, "skipped": 0})
        self.assertEqual([row["id"] for row in manifest["reports"]], list(collect_reports.SCOPES["all"]))
        self.assertEqual(json.loads((self.output / "manifest.json").read_text()), manifest)
        self.assertEqual(set(manifest["files"]), {"dashboard.html", *[name + ".json" for name in self.data]})
        for name, metadata in manifest["files"].items():
            raw = (self.output / name).read_bytes()
            self.assertEqual(metadata, {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()})
        self.assertEqual([path.read_bytes() for path in paths], originals)
        self.assertIn("36</strong><span>Passed", (self.output / "dashboard.html").read_text())

    def test_explicit_subsets(self):
        for scope, count in (("climate", 12), ("consumers", 24)):
            output = self.root / scope
            manifest = collect_reports.collect(self.inputs(collect_reports.SCOPES[scope]), output, scope)
            self.assertEqual(manifest["totals"]["passed"], count)
            self.assertEqual(manifest["scope"], scope)

    def test_missing_duplicate_and_wrong_scope(self):
        paths = self.inputs(tuple(self.data))
        for selected, scope in ((paths[:3], "all"), (paths[:3] + [paths[0]], "all"),
                                (paths[:2], "consumers"), (paths, "unknown")):
            with self.subTest(scope=scope), self.assertRaises(ValueError):
                collect_reports.collect(selected, self.output, scope)
            self.assertFalse(self.output.exists())

    def test_invalid_input_before_any_output(self):
        paths = self.inputs(tuple(self.data))
        paths[-1].write_text('{"status":"pass","status":"fail"}')
        with self.assertRaises(ValueError):
            collect_reports.collect(paths, self.output)
        self.assertFalse(self.output.exists())

    def test_existing_directory_preserved(self):
        paths = self.inputs(tuple(self.data))
        self.output.mkdir()
        sentinel = self.output / "manifest.json"
        sentinel.write_text("existing")
        with self.assertRaises(FileExistsError):
            collect_reports.collect(paths, self.output)
        self.assertEqual(sentinel.read_text(), "existing")
        self.assertEqual(list(self.output.iterdir()), [sentinel])

    def test_cli_existing_output_recovery(self):
        self.output.mkdir()
        sentinel = self.output / "keep.txt"
        sentinel.write_text("previous")
        args = ["--output-dir", str(self.output), *map(str, self.inputs(tuple(self.data)))]
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(collect_reports.main(args), 2)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("Choose a new --output-dir", err.getvalue())
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertEqual(sentinel.read_text(), "previous")

    def test_failure_and_error_retained(self):
        self.data["cosa"]["cases"][0]["matches_expected"] = False
        self.data["cosa"]["summary"]["matched"] = 11
        self.data["cosa"]["status"] = "fail"
        self.data["climate-recovery"].update(status="error", stages=[
            {"name": "environment", "status": "error", "reason": "stage-execution-failed"}])
        manifest = collect_reports.collect(self.inputs(tuple(self.data)), self.output)
        self.assertEqual(manifest["status"], "error")
        self.assertEqual(manifest["totals"], {"tests": 30, "passed": 29, "failed": 1, "skipped": 0})
        self.assertIn("stage execution failed", (self.output / "dashboard.html").read_text())

    def test_cli_failure_status_and_report(self):
        self.data["kasa-energy"]["cases"][0]["matches_expected"] = False
        self.data["kasa-energy"]["summary"]["matched"] = 11
        self.data["kasa-energy"]["status"] = "fail"
        args = ["--scope", "consumers", "--output-dir", str(self.output),
                *map(str, self.inputs(("cosa", "kasa-energy")))]
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(collect_reports.main(args), 1)
        self.assertEqual(json.loads(out.getvalue())["status"], "fail")
        self.assertTrue((self.output / "manifest.json").exists())

    def test_cli_invalid_no_success_output(self):
        args = ["--output-dir", str(self.output), str(self.root / "absent.json")]
        with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
            self.assertEqual(collect_reports.main(args), 2)
        self.assertFalse(out.getvalue())
        self.assertNotIn(str(self.root), err.getvalue())
        self.assertFalse(self.output.exists())

    def test_render_failure_before_output(self):
        paths = self.inputs(tuple(self.data))
        with patch.object(collect_reports, "render_many", side_effect=ValueError("render failed")):
            with self.assertRaises(ValueError):
                collect_reports.collect(paths, self.output)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
