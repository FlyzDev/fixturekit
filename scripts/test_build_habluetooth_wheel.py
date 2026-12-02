import hashlib
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import build_habluetooth_wheel as build


class SourceIntegrityTests(unittest.TestCase):
    def test_verified_bytes_and_tampering(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / build.SOURCE_NAME
            original = b"synthetic source archive"
            source.write_bytes(original)
            with patch.object(build, "SOURCE_SIZE", len(original)), patch.object(
                build, "SOURCE_SHA256", hashlib.sha256(original).hexdigest()
            ):
                self.assertEqual(build.verify_source(source), original)
                for raw in (b"", original + b"x", b"x" * len(original)):
                    source.write_bytes(raw)
                    with self.assertRaises(ValueError):
                        build.verify_source(source)

    def test_wrong_filename_and_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "other.tar.gz").touch()
            (root / build.SOURCE_NAME).mkdir()
            for path in (root / "other.tar.gz", root / build.SOURCE_NAME):
                with self.assertRaises(ValueError):
                    build.verify_source(path)


    def test_all_build_children_use_fixed_environment(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "candidate"
            def fake_run(args, **kwargs):
                env = kwargs["env"]
                self.assertNotIn("UV_OFFLINE", env)
                self.assertNotIn("PIP_TARGET", env)
                self.assertNotIn("PYTHONPATH", env)
                self.assertEqual(env["UV_NO_CONFIG"], "1")
                self.assertEqual(env["PYTHONNOUSERSITE"], "1")
                if args[:2] == ["uv", "build"]:
                    self.assertEqual(env["SOURCE_DATE_EPOCH"], "1704067200")
                    self.assertIn("--offline", args)
                    (output / "habluetooth-7.2.2-test.whl").write_bytes(b"test wheel")
            with patch.dict(os.environ, {"UV_OFFLINE": "1", "PIP_TARGET": "bad",
                                         "PYTHONPATH": "bad", "SOURCE_DATE_EPOCH": "1"}), \
                    patch.object(build.subprocess, "run", side_effect=fake_run) as run:
                result = build.build_candidate(b"synthetic", output, build.SOURCE_NAME,
                    build.SOURCE_SHA256, "habluetooth-7.2.2-", source_date_epoch=1704067200)
                self.assertEqual(run.call_count, 3)
                self.assertEqual(result["source_date_epoch"], 1704067200)
                self.assertEqual(os.environ["SOURCE_DATE_EPOCH"], "1")


if __name__ == "__main__":
    unittest.main()
