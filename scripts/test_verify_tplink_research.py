"""Fixed evidence verifier regression tests without network or HA."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import verify_tplink_research as verifier


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.revision = "a" * 40
        self.source = b"\n".join(("--hash=sha256:" + h).encode()
                                  for h in verifier.SOURCES.values())
        scratch = self.source
        wheels = {}
        for i, (name, old) in enumerate(verifier.SOURCES.items()):
            new = str(i + 1) * 64
            scratch = scratch.replace(old.encode(), new.encode())
            wheels[name] = {"source_sha256": old, "wheel_sha256": new}
        (self.root / "tplink.txt").write_bytes(scratch)
        self.write("build-evidence.json", {"original_lock_sha256": verifier.digest(self.source),
                   "scratch_lock_sha256": verifier.digest(scratch), "wheels": wheels})
        self.write("ha-toolchain-evidence.json", {"revision": self.revision,
                   "input_sha256": {name: verifier.digest(name.encode()) for name in verifier.INPUTS}})
        (self.root / "inventory.txt").write_text("example==1.0\n")
        self.write("advisories.json", {"dependencies": [{"name": "example", "version": "1.0", "vulns": []}]})
        self.write("execution.json", {"status": "pass", "scope": verifier.SCOPE,
                   "stage": "lifecycle", "audit": {"packages": 1, "affected": 0}})
        self.write("lifecycle.json", {"schema_version": 1, "scope": verifier.SCOPE,
                   "status": "pass", "exit_code": 0, "valid_counts": True, "tests": 1,
                   "failures": 0, "errors": 0, "skipped": 0})

    def write(self, name, value):
        (self.root / name).write_text(json.dumps(value))

    def verify(self):
        with patch.object(verifier, "git_bytes", side_effect=lambda rev, name:
                          self.source if name == verifier.LOCK else name.encode()):
            return verifier.verify(self.root, self.revision)

    def test_complete(self):
        self.assertEqual(self.verify()["files_checked"], 7)
        self.assertFalse(self.verify()["attestation"])

    def test_corruption(self):
        for name in ("tplink.txt", "lifecycle.json", "advisories.json", "ha-toolchain-evidence.json"):
            path = self.root / name
            original = path.read_bytes()
            path.write_text("{}")
            with self.assertRaises((ValueError, KeyError, TypeError)):
                self.verify()
            path.write_bytes(original)

    def test_duplicate_json_rejected(self):
        (self.root / "execution.json").write_text('{"status":"error","status":"pass"}')
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.verify()

    def test_missing_and_extra_files(self):
        path = self.root / "execution.json"
        path.rename(self.root / "unexpected.json")
        with self.assertRaisesRegex(ValueError, "inventory"):
            self.verify()

    def test_oversized(self):
        (self.root / "inventory.txt").write_bytes(b"x" * (verifier.MAX_BYTES + 1))
        with self.assertRaisesRegex(ValueError, "size limit"):
            self.verify()


if __name__ == "__main__":
    unittest.main()
