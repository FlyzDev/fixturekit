import hashlib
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


if __name__ == "__main__":
    unittest.main()
