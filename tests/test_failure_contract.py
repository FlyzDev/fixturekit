"""Cross-entry-point rejection contracts for bounded synthetic files."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.audit import main as audit_main
from iot_fixturekit.cli import main as projection_main
from iot_fixturekit.tuya import main as tuya_main


def invoke(main, args):
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = main(args)
    return code, stdout.getvalue(), stderr.getvalue()


class FailureContractTests(unittest.TestCase):
    def test_oversized_input_consistent_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "synthetic-private-name.json"
            with source.open("wb") as handle:
                handle.truncate(8 * 1024 * 1024 + 1)
            policy = root / "policy.json"
            policy.write_text('{"type":"boolean"}')
            output = root / "candidate"
            output.mkdir()
            for main, args in (
                (projection_main, [str(source), "--policy", str(policy), "--profile", "demo"]),
                (audit_main, [str(source)]),
                (tuya_main, [str(source), "--output-dir", str(output)]),
            ):
                with self.subTest(main=main.__module__):
                    code, stdout, stderr = invoke(main, args)
                    self.assertEqual(code, 2)
                    self.assertNotIn(str(source), stdout + stderr)
                    if main is not audit_main:
                        self.assertEqual(stdout, "")
                    else:
                        self.assertEqual(json.loads(stdout), {"file_index": 1, "error": "unreadable-or-invalid"})
            self.assertEqual(list(output.iterdir()), [])

    def test_mixed_audit_status_error_takes_precedence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bad, invalid, clean = [root / name for name in ("finding.json", "invalid.json", "clean.json")]
            bad.write_text('{"password":"SYNTHETIC_MARKER"}')
            invalid.write_text('{"value":1,"value":2}')
            clean.write_text('{"value":true}')
            for paths in ((bad, invalid, clean), (invalid, clean, bad)):
                code, stdout, stderr = invoke(audit_main, list(map(str, paths)))
                rows = [json.loads(line) for line in stdout.splitlines()]
                self.assertEqual(code, 2)
                self.assertEqual([row["file_index"] for row in rows], [1, 2, 3])
                self.assertEqual(sum("error" in row for row in rows), 1)
                self.assertEqual(sum(bool(row.get("findings")) for row in rows), 1)
                self.assertNotIn("SYNTHETIC_MARKER", stdout + stderr)
                self.assertNotIn(str(root), stdout + stderr)
                self.assertEqual(stderr, "")

    def test_invalid_placeholder_policy_stops_processing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            policy = root / "policy.json"
            policy.write_text('{"version":2,"placeholders":[]}')
            code, stdout, stderr = invoke(audit_main, [str(root / "missing.json"), "--policy", str(policy)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads(stdout), {"error": "invalid-placeholder-policy"})
            self.assertEqual(stderr, "")
