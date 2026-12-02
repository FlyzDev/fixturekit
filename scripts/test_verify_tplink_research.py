"""Fixed evidence verifier regression tests without network or HA."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import verify_tplink_research as verifier
import tplink_research_manifest as manifest
from tplink_trace import STAGES


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.revision = "a" * 40
        self.source = b"example==1.0 " + bytes([92, 10]) + b"\n".join(("    --hash=sha256:" + h).encode()
                                  for h in verifier.SOURCES.values())
        scratch = self.source
        wheels = {}
        for i, (name, old) in enumerate(verifier.SOURCES.items()):
            new = str(i + 1) * 64
            scratch = scratch.replace(old.encode(), new.encode())
            wheels[name] = {"source_sha256": old, "wheel_sha256": new,
                            "platform": "linux", "python": "3.14.10", "status": "candidate",
                            "wheel": ("habluetooth-7.2.2-cp314-cp314-linux_x86_64.whl",
                                      "pyric-0.1.6.3-py2.py3-none-any.whl",
                                      "pyturbojpeg-1.8.3-py3-none-any.whl")[i]}
            if i:
                wheels[name]["source_date_epoch"] = 1704067200
        (self.root / "tplink.txt").write_bytes(scratch)
        self.write("build-evidence.json", {"status": "research-only-observed-not-attested", "original_lock_sha256": verifier.digest(self.source),
                   "scratch_lock_sha256": verifier.digest(scratch), "wheels": wheels})
        self.write("ha-toolchain-evidence.json", {"revision": self.revision, "platform": "linux", "architecture": "x86_64",
                   "python": "3.14.10", "python_abi": "cpython-314-x86_64-linux-gnu",
                   "uv": "uv 0.13.12", "schema_version": 1, "status": "observed-not-attested",
                   "output_sha256": {n: "0" * 64 for n in ("climate.txt", "cosa.txt", "ha-network.txt", "wheel-manifests.json")},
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

    def verify(self, *, legacy=True):
        with patch.object(verifier, "git_bytes", side_effect=lambda rev, name:
                          self.source if name == verifier.LOCK else name.encode()):
            return verifier.verify(self.root, self.revision, legacy=legacy)

    def test_complete(self):
        self.assertEqual(self.verify()["files_checked"], 7)
        self.assertFalse(self.verify()["attestation"])

    def trace(self):
        self.write("switch-trace.json", {"schema_version": 1, "observations": [
            {"stage": stage, "state": state, "available": available,
             "fixture": {"schema_version": 1, "profile": "synthetic-tplink-switch",
                         "data": {"relay_state": relay}}}
            for stage, state, available, relay in STAGES]})

    def manifest(self):
        self.trace()
        self.write(verifier.NAME, {"schema_version": 2, "status": "observed-not-attested",
                   "revision": self.revision,
                   "source_sha256": {name: verifier.digest(self.source if name == verifier.LOCK else name.encode())
                                     for name in verifier.SOURCE_FILES},
                   "evidence_sha256": {name: verifier.digest((self.root / name).read_bytes())
                                       for name in verifier.FILES}})

    def test_manifest_required_and_valid(self):
        with self.assertRaisesRegex(ValueError, "inventory"):
            self.verify(legacy=False)
        self.manifest()
        self.assertEqual(self.verify(legacy=False)["files_checked"], 9)

    def test_stable_rejects_legacy_and_beta_manifest(self):
        with self.assertRaisesRegex(ValueError, "schema 3"):
            verifier.verify(self.root, self.revision, legacy=True, stable=True)
        self.manifest()
        with self.assertRaisesRegex(ValueError, "manifest"):
            verifier.verify(self.root, self.revision, stable=True)

    def test_stable_schema_and_exact_version_guard(self):
        stable_pins = {**verifier.STABLE_VERSIONS, "example": "1.0"}
        extra = b"".join((name+"=="+version+" "+chr(92)+"\n").encode()
                         for name, version in verifier.STABLE_VERSIONS.items())
        self.source = extra + self.source
        scratch = extra + (self.root / "tplink.txt").read_bytes()
        (self.root / "tplink.txt").write_bytes(scratch)
        build = json.loads((self.root / "build-evidence.json").read_text())
        build["original_lock_sha256"] = verifier.digest(self.source)
        build["scratch_lock_sha256"] = verifier.digest(scratch)
        self.write("build-evidence.json", build)
        (self.root / "inventory.txt").write_text("".join(k+"=="+v+"\n" for k,v in stable_pins.items()))
        self.write("advisories.json", {"dependencies": [
            {"name": k, "version": v, "vulns": []} for k,v in stable_pins.items()]})
        self.write("execution.json", {"status": "pass", "scope": verifier.SCOPE,
                   "stage": "lifecycle", "audit": {"packages": len(stable_pins), "affected": 0}})
        self.trace()
        initial = {"revision": self.revision, "source_sha256": {
            n: verifier.digest(self.source if n == verifier.STABLE_LOCK else n.encode())
            for n in manifest.STABLE_SOURCE_FILES}}
        with patch.object(manifest, "snapshot", return_value=initial):
            manifest.write_manifest(self.root, initial, stable=True)
        with patch.object(verifier, "git_bytes", side_effect=lambda rev, name:
                          self.source if name == verifier.STABLE_LOCK else name.encode()):
            self.assertEqual(verifier.verify(self.root, self.revision, stable=True)["files_checked"], 9)
            with self.assertRaisesRegex(ValueError, "manifest"):
                verifier.verify(self.root, self.revision)
            with patch.dict(verifier.STABLE_VERSIONS, {"homeassistant": "2026.12.0b6"}):
                with self.assertRaisesRegex(ValueError, "stable version"):
                    verifier.verify(self.root, self.revision, stable=True)

    def test_manifest_source_and_evidence_tampering(self):
        self.manifest()
        p = self.root / verifier.NAME
        m = json.loads(p.read_text())
        m["source_sha256"][verifier.SOURCE_FILES[0]] = "0" * 64
        self.write(verifier.NAME, m)
        with self.assertRaisesRegex(ValueError, "pilot source"):
            self.verify(legacy=False)
        self.manifest()
        (self.root / "execution.json").write_text("{}")
        with self.assertRaisesRegex(ValueError, "manifest"):
            self.verify(legacy=False)

    def test_manifest_writer_rejects_changed_snapshot(self):
        with patch.object(manifest, "snapshot", return_value={"revision": "changed"}):
            with self.assertRaisesRegex(ValueError, "changed"):
                manifest.write_manifest(self.root, {"revision": self.revision})
        self.assertFalse((self.root / verifier.NAME).exists())

    def test_manifest_writer_and_verifier(self):
        self.trace()
        initial = {"revision": self.revision,
                   "source_sha256": {name: verifier.digest(self.source if name == verifier.LOCK else name.encode())
                                     for name in verifier.SOURCE_FILES}}
        with patch.object(manifest, "snapshot", return_value=initial):
            manifest.write_manifest(self.root, initial)
        self.assertEqual(self.verify(legacy=False)["pilot_source_digests"], len(verifier.SOURCE_FILES))

    def test_trace_semantics_even_if_manifest_rehashed(self):
        self.manifest()
        path = self.root / "switch-trace.json"
        data = json.loads(path.read_text())
        data["observations"][3]["available"] = True
        self.write(path.name, data)
        m = json.loads((self.root / verifier.NAME).read_text())
        m["evidence_sha256"][path.name] = verifier.digest(path.read_bytes())
        self.write(verifier.NAME, m)
        with self.assertRaisesRegex(ValueError, "observation"):
            self.verify(legacy=False)

    def test_exact_lock_inventory(self):
        lines = ["base==1", "linux-only==2 ; sys_platform == 'linux'",
                 "mac-only==3 ; sys_platform == 'darwin'",
                 "cpython-only==4 ; implementation_name != 'PyPy'"]
        raw = (" " + chr(92) + "\n").join(lines) + " " + chr(92) + "\n"
        self.assertEqual(verifier.locked_inventory(raw.encode(), "linux"),
                         {"base": "1", "linux-only": "2", "cpython-only": "4"})
        self.assertEqual(verifier.locked_inventory(raw.encode(), "darwin"),
                         {"base": "1", "mac-only": "3", "cpython-only": "4"})
        with self.assertRaisesRegex(ValueError, "unsupported lock marker"):
            verifier.locked_inventory(("base==1 ; python_version == '3.14' " + chr(92)).encode(), "linux")

    def test_audit_and_inventory_cannot_omit_locked_package(self):
        (self.root / "inventory.txt").write_text("other==1.0\n")
        self.write("advisories.json", {"dependencies": [{"name": "other", "version": "1.0", "vulns": []}]})
        with self.assertRaisesRegex(ValueError, "active lock"):
            self.verify()

    def test_wrong_wheel_metadata_rejected(self):
        path = self.root / "build-evidence.json"
        original = path.read_bytes()
        for key, value in (("wheel", "other-7.2.2-cp314-cp314-linux_x86_64.whl"),
                           ("platform", "darwin"), ("python", "3.14.9"),
                           ("status", "published")):
            data = json.loads(original)
            data["wheels"]["habluetooth-7.2.2.tar.gz"][key] = value
            self.write(path.name, data)
            with self.assertRaisesRegex(ValueError, "wheel identity"):
                self.verify()
        path.write_bytes(original)

    def test_wrong_toolchain_metadata_rejected(self):
        path = self.root / "ha-toolchain-evidence.json"
        original = path.read_bytes()
        for key, value in (("python_abi", "cpython-313"), ("uv", "uv 0.1.0"),
                           ("output_sha256", {})):
            data = json.loads(original)
            data[key] = value
            self.write(path.name, data)
            with self.assertRaises(ValueError):
                self.verify()
        path.write_bytes(original)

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
