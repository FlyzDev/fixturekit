"""Offline collection verification is distinct from report success."""
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from examples.studio.collect_reports import collect, SCOPES
from examples.studio.verify_collection import verify, main
from test_chaos_view import report

ROOT = Path(__file__).resolve().parents[2] / "docs"


class VerificationTests(unittest.TestCase):
    def test_both_recorded_collections(self):
        for name, count, files in (("studio-demo", 36, 5), ("studio-extended-demo", 47, 8)):
            result = verify(ROOT / name)
            self.assertEqual(result["totals"]["passed"], count)
            self.assertEqual(result["files_verified"], files)
            self.assertEqual(result["integrity"], "pass")

    def test_failed_run_can_have_valid_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            value = report()
            value["cases"][0]["status"] = "fail"
            value["status"] = "fail"
            source.write_text(json.dumps(value))
            target = root / "collection"
            collect([source], target, "network")
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([str(target)]), 0)
            result = json.loads(out.getvalue())
            self.assertEqual(result["report_status"], "fail")
            self.assertEqual(result["integrity"], "pass")

    def test_tamper_missing_and_noncanonical_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text(json.dumps(report()))
            for i, name in enumerate(("dashboard.html", "network-chaos.json", "manifest.json")):
                target = root / str(i)
                collect([source], target, "network")
                path = target / name
                path.write_bytes(path.read_bytes() + b" ")
                with self.assertRaises(ValueError):
                    verify(target)
            target = root / "missing"
            collect([source], target, "network")
            (target / "dashboard.html").unlink()
            with self.assertRaises((ValueError, OSError)):
                verify(target)

    def test_manifest_path_and_duplicate_keys_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text(json.dumps(report()))
            target = root / "collection"
            collect([source], target, "network")
            path = target / "manifest.json"
            value = json.loads(path.read_text())
            value["reports"][0]["file"] = "../source.json"
            path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                verify(target)
            path.write_text('{"scope":"all","scope":"network"}')
            with self.assertRaises(ValueError):
                verify(target)

    def test_failure_cli_does_not_leak_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            with contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([tmp]), 2)
            self.assertNotIn(tmp, err.getvalue())
            self.assertEqual(out.getvalue(), "")

    def test_oversized_files_and_invalid_encodings(self):
        from examples.studio.render_report import MAX_BYTES
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text(json.dumps(report()))
            for i, name in enumerate(("manifest.json", "network-chaos.json", "dashboard.html")):
                target = root / str(i)
                collect([source], target, "network")
                with (target / name).open("ab") as handle:
                    handle.truncate(MAX_BYTES + 1)
                with self.assertRaises(ValueError):
                    verify(target)
            target = root / "encoding"
            collect([source], target, "network")
            (target / "manifest.json").write_bytes(b"\xff")
            with self.assertRaises(ValueError):
                verify(target)

    def test_manifest_forged_counts_and_hashes_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text(json.dumps(report()))
            target = root / "collection"
            collect([source], target, "network")
            path = target / "manifest.json"
            original = path.read_bytes()
            for key, value in (("schema_version", True), ("totals", {"passed": 999}),
                               ("files", {}), ("status", "error")):
                forged = json.loads(original)
                forged[key] = value
                path.write_text(json.dumps(forged, sort_keys=True, indent=2) + "\n")
                with self.assertRaises(ValueError):
                    verify(target)

    def test_symlink_reports_rejected_without_reading_target(self):
        from examples.studio.render_report import read_report
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root / "source.json"
            source.write_text(json.dumps(report()))
            target = root / "collection"
            collect([source], target, "network")
            path = target / "network-chaos.json"
            path.unlink()
            try:
                path.symlink_to(source)
            except (OSError, NotImplementedError):
                self.skipTest("symlinks unavailable on this platform")
            with self.assertRaises(ValueError):
                read_report(path)
            with self.assertRaises(ValueError):
                verify(target)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "POSIX FIFO required")
    def test_fifo_rejected_without_blocking(self):
        from examples.studio.render_report import read_report
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fifo.json"
            os.mkfifo(path)
            with self.assertRaises(ValueError):
                read_report(path)

    def test_exact_bound_and_directory_rejection(self):
        from examples.studio.render_report import MAX_BYTES, read_bounded_file
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "boundary"
            path.write_bytes(b"x" * MAX_BYTES)
            self.assertEqual(len(read_bounded_file(path, MAX_BYTES)), MAX_BYTES)
            with self.assertRaises(ValueError):
                read_bounded_file(path, MAX_BYTES - 1)
            with self.assertRaises(ValueError):
                read_bounded_file(root, MAX_BYTES)
