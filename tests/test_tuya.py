import contextlib
import copy
import io
import json
import os
import tempfile
import unittest
from pathlib import Path

from iot_fixturekit.core import FixtureError
from iot_fixturekit.tuya import AuditRejected, convert_diagnostics, main

EXAMPLE = Path("examples/synthetic-tuya-diagnostics.json")
GOLDEN = Path("tests/golden/cz_DemoPlug01.json")


def sample():
    return json.loads(EXAMPLE.read_text())


class TuyaTests(unittest.TestCase):
    def test_golden_semantics(self):
        name, candidate = convert_diagnostics(sample())
        self.assertEqual(name, GOLDEN.name)
        self.assertEqual(candidate, json.loads(GOLDEN.read_text()))

    def test_no_input_mutation(self):
        source = sample()
        before = copy.deepcopy(source)
        _, candidate = convert_diagnostics(source)
        candidate["status"]["switch_1"] = False
        self.assertEqual(source, before)

    def test_preserves_case(self):
        self.assertEqual(convert_diagnostics(sample())[0], "cz_DemoPlug01.json")

    def test_missing_data(self):
        for value in (None, {}, {"data": []}):
            with self.subTest(value=value), self.assertRaises(FixtureError):
                convert_diagnostics(value)

    def test_path_traversal_rejected(self):
        for key in ("category", "product_id"):
            source = sample()
            source["data"][key] = "../escape"
            with self.assertRaises(FixtureError):
                convert_diagnostics(source)

    def test_invalid_status(self):
        source = sample()
        source["data"]["status"] = []
        with self.assertRaises(FixtureError):
            convert_diagnostics(source)

    def test_optional_status_preserved(self):
        source = sample()
        del source["data"]["status"]
        self.assertNotIn("status", convert_diagnostics(source)[1])

    def test_detectable_secret_rejected(self):
        source = sample()
        source["data"]["status"]["password"] = "DEMO_SECRET"
        with self.assertRaises(AuditRejected) as cm:
            convert_diagnostics(source)
        self.assertEqual(cm.exception.rules, ("sensitive-field",))
        self.assertNotIn("DEMO_SECRET", str(cm.exception))

    def test_unrecognized_datapoints_preserved_for_review(self):
        source = sample()
        source["data"]["status"]["custom_dp"] = {"enabled": True}
        self.assertEqual(convert_diagnostics(source)[1]["status"]["custom_dp"], {"enabled": True})

    def invoke(self, path, directory):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            result = main([str(path), "--output-dir", str(directory)])
        return result, out.getvalue(), err.getvalue()

    def test_cli_golden_bytes_and_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            code, output, error = self.invoke(EXAMPLE, directory)
            target = Path(directory) / GOLDEN.name
            self.assertEqual(code, 0)
            self.assertEqual(target.read_bytes(), GOLDEN.read_bytes())
            self.assertTrue(json.loads(output)["manual_review_required"])
            self.assertEqual(error, "")
            if os.name == "posix":
                self.assertEqual(target.stat().st_mode & 0o777, 0o600)

    def test_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / GOLDEN.name
            target.write_text("keep me")
            self.assertEqual(self.invoke(EXAMPLE, directory)[0], 2)
            self.assertEqual(target.read_text(), "keep me")

    def test_cli_rejection_no_output_file_or_value(self):
        with tempfile.TemporaryDirectory() as directory:
            source = sample()
            source["data"]["status"]["password"] = "DEMO_SECRET"
            raw = Path(directory) / "raw.json"
            raw.write_text(json.dumps(source))
            code, out, err = self.invoke(raw, directory)
            self.assertEqual(code, 1)
            self.assertEqual(out, "")
            self.assertNotIn("DEMO_SECRET", err)
            self.assertEqual(list(Path(directory).iterdir()), [raw])

    def test_cli_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = Path(directory) / "raw.json"
            raw.write_text('{"data":{},"data":{}}')
            self.assertEqual(self.invoke(raw, directory)[0], 2)

    def test_cli_missing_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(self.invoke(EXAMPLE, Path(directory) / "missing")[0], 2)

    def test_utf8_output_exact_boundary_and_newline(self):
        from unittest.mock import patch
        from iot_fixturekit.tuya import serialize_candidate
        data = {"label": "ç"}
        expected = (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
        with patch("iot_fixturekit.tuya.MAX_CANDIDATE_BYTES", len(expected)):
            self.assertEqual(serialize_candidate(data), expected)
        with patch("iot_fixturekit.tuya.MAX_CANDIDATE_BYTES", len(expected) - 1):
            with self.assertRaisesRegex(FixtureError, "output exceeds"):
                serialize_candidate(data)

    def test_output_limit_prevents_file_creation_and_api_result(self):
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as directory:
            with patch("iot_fixturekit.tuya.MAX_CANDIDATE_BYTES", 32):
                with self.assertRaisesRegex(FixtureError, "output exceeds"):
                    convert_diagnostics(sample())
                code, stdout, stderr = self.invoke(EXAMPLE, directory)
            self.assertEqual(code, 2)
            self.assertEqual(stdout, "")
            self.assertEqual(json.loads(stderr), {"status": "invalid-or-unwritable"})
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_excluded_fields_not_copied(self):
        from unittest.mock import patch
        source = sample()
        ignored = []
        ignored.append(ignored)
        source["data"]["id"] = ignored
        source["data"]["status"]["device_info"] = ignored
        _, candidate = convert_diagnostics(source)
        self.assertNotIn("id", candidate)
        self.assertEqual(candidate["status"]["device_info"], "")
        self.assertIs(source["data"]["id"], ignored)
        self.assertIs(source["data"]["status"]["device_info"], ignored)

    def test_retained_cycle_rejected_before_deepcopy(self):
        from unittest.mock import patch
        source = sample()
        cycle = []
        cycle.append(cycle)
        source["data"]["custom_dp"] = cycle
        with patch("iot_fixturekit.tuya.copy.deepcopy") as copy_fn:
            with self.assertRaises(ValueError):
                convert_diagnostics(source)
            copy_fn.assert_not_called()
