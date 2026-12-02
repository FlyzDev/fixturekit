import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ha_probe_evidence as probe


class ToolchainEvidenceTests(unittest.TestCase):
    def test_fixed_inputs_and_outputs_are_hashed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("ha-network.txt", "cosa.txt", "climate.txt", "wheel-manifests.json"):
                (root / name).write_bytes(name.encode())
            with patch.object(probe, "tool_version", return_value="test tool"):
                value = probe.write_evidence(root)
            self.assertEqual(value["status"], "observed-not-attested")
            self.assertEqual(len(value["input_sha256"]), 11)
            self.assertEqual(value["output_sha256"]["cosa.txt"],
                             hashlib.sha256(b"cosa.txt").hexdigest())
            self.assertTrue((root / "toolchain-evidence.json").is_file())
            (root / "cosa.txt").unlink()
            with patch.object(probe, "tool_version", return_value="test tool"):
                with self.assertRaises(FileNotFoundError):
                    probe.evidence(root)

    def test_empty_or_oversized_tool_output_fails(self):
        for data in (b"", b"x" * (probe.MAX_TEXT + 1)):
            with self.subTest(size=len(data)), patch.object(probe.subprocess, "run") as run:
                run.return_value.stdout = data
                with self.assertRaises(ValueError):
                    probe.tool_version(["cc", "--version"])


if __name__ == "__main__":
    unittest.main()
