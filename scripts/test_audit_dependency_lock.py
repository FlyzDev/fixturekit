import unittest
from audit_dependency_lock import assess, check_direct_pins, ROOT


class AuditCoverageTests(unittest.TestCase):
    def test_complete_and_affected(self):
        result = assess("Example_Name==1.0\n", {"dependencies": [
            {"name": "example-name", "version": "1.0", "vulns": []}]})
        self.assertEqual(result, {"packages": 1, "affected": 0})
        self.assertEqual(assess("example==1\n", {"dependencies": [
            {"name": "example", "version": "1", "vulns": [{"id": "test"}]}]})["affected"], 1)

    def test_incomplete_mismatched_and_skipped(self):
        for rows in ([], [{"name": "x", "version": "2", "vulns": []}],
                     [{"name": "x", "skip_reason": "unknown"}],
                     [{"name": "x", "version": "1", "vulns": []}] * 2):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                assess("x==1\n", {"dependencies": rows})

    def test_direct_pins_match_and_drift_rejected(self):
        for name in ("replay", "kasa-energy", "kasa-network", "network-chaos"):
            lock = (ROOT / "requirements" / "locks" / (name + ".txt")).read_text()
            check_direct_pins(name, lock)
            with self.assertRaises(ValueError):
                check_direct_pins(name, lock.replace("iot-fixturekit==0.1.0a7", "iot-fixturekit==0.1.0a8"))

    def test_duplicate_inventory(self):
        with self.assertRaises(ValueError):
            assess("x_y==1\nx-y==1\n", {"dependencies": []})


if __name__ == "__main__":
    unittest.main()
