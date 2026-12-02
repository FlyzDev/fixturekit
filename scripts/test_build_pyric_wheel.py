"""Validate PyRIC's independent fixed archive gate."""
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import build_pyric_wheel as build


class PyricSourceTests(unittest.TestCase):
    def test_source_identity_and_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / build.SOURCE_NAME
            raw = b"synthetic-pyric-source"
            path.write_bytes(raw)
            with patch.object(build, "SOURCE_SIZE", len(raw)), patch.object(
                build, "SOURCE_SHA256", hashlib.sha256(raw).hexdigest()
            ):
                self.assertEqual(build.verify_source(path), raw)
                path.write_bytes(b"x" * len(raw))
                with self.assertRaises(ValueError):
                    build.verify_source(path)
                other = path.with_name("habluetooth-7.2.2.tar.gz")
                other.write_bytes(raw)
                with self.assertRaises(ValueError):
                    build.verify_source(other)


if __name__ == "__main__":
    unittest.main()
