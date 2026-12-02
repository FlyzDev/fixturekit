import unittest
from pathlib import Path
import copy
import probe_ha_wheels as probe


class CandidateLockTests(unittest.TestCase):
    def setUp(self):
        self.data = {}
        for module, name in ((probe.hab, "habluetooth-7.2.2-candidate.whl"),
                             (probe.pyric, "pyric-0.1.6.3-candidate.whl")):
            self.data[module.SOURCE_NAME] = {"source_sha256": module.SOURCE_SHA256,
                                            "wheel": name, "wheel_sha256": "a" * 64}

    def test_fixed_candidate_hash_substitution(self):
        for name in ("ha-network", "cosa", "climate"):
            raw = (probe.ROOT / "requirements/candidates" / (name + ".txt")).read_text()
            patched = probe.patch_lock(raw, self.data)
            self.assertEqual(patched.count("--hash=sha256:" + "a" * 64), 2)
            self.assertNotIn(probe.hab.SOURCE_SHA256, patched)
            self.assertNotIn(probe.pyric.SOURCE_SHA256, patched)

    def test_candidate_direct_pins_are_current(self):
        for name in probe.DIRECT_INPUTS:
            raw = (probe.ROOT / "requirements/candidates" / (name + ".txt")).read_text()
            probe.check_direct_pins(name, raw)
            with self.assertRaisesRegex(ValueError, "direct pins"):
                probe.check_direct_pins(name, raw.replace("iot-fixturekit==0.1.0a9", "iot-fixturekit==0.1.0a7"))
        raw = (probe.ROOT / "requirements/candidates/climate.txt").read_text()
        with self.assertRaisesRegex(ValueError, "direct pins"):
            probe.check_direct_pins("climate", raw.replace("pillow==13.0.0", "pillow==12.3.0"))

    def test_wrong_identity_or_missing_source_fails(self):
        raw = (probe.ROOT / "requirements/candidates/ha-network.txt").read_text()
        with self.assertRaises(ValueError):
            probe.patch_lock("", self.data)
        with self.assertRaises(ValueError):
            probe.patch_lock(raw + raw, self.data)
        for key, value in (("source_sha256", "bad"), ("wheel", "other.whl"), ("wheel_sha256", "x"*64)):
            data = copy.deepcopy(self.data)
            data[probe.hab.SOURCE_NAME][key] = value
            with self.assertRaises(ValueError):
                probe.patch_lock(raw, data)


if __name__ == "__main__":
    unittest.main()
