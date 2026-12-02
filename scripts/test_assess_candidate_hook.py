"""The unpublished candidate exception cannot excuse external advisory gaps."""
import unittest

from assess_candidate_hook import assess_candidate

INVENTORY = "iot-fixturekit==0.1.0a10\npip==26.3\n"
CANDIDATE = {"name": "iot-fixturekit", "skip_reason":
             "Dependency not found on PyPI and could not be audited: iot-fixturekit (0.1.0a10)"}
PIP = {"name": "pip", "version": "26.3", "vulns": []}


class CandidateAuditTests(unittest.TestCase):
    def test_exact_unpublished_candidate(self):
        result = assess_candidate(INVENTORY, {"dependencies": [CANDIDATE, PIP]})
        self.assertEqual(result, {"packages": 1, "affected": 0,
                                  "unpublished_candidate": "iot-fixturekit==0.1.0a10"})

    def test_public_candidate_full_coverage(self):
        result = assess_candidate(INVENTORY, {"dependencies": [
            {"name": "iot-fixturekit", "version": "0.1.0a10", "vulns": []}, PIP]})
        self.assertEqual(result, {"packages": 2, "affected": 0, "unpublished_candidate": None})

    def test_external_advisory_is_not_waived(self):
        result = assess_candidate(INVENTORY, {"dependencies": [
            CANDIDATE, {**PIP, "vulns": [{"id": "synthetic"}]}]})
        self.assertEqual(result["affected"], 1)

    def test_incomplete_or_wrong_inventory_rejected(self):
        for rows in ([CANDIDATE], [PIP], [CANDIDATE, CANDIDATE, PIP],
                     [CANDIDATE, {"name": "pip", "skip_reason": "unknown"}],
                     [{**CANDIDATE, "skip_reason": "network error"}, PIP],
                     [CANDIDATE, {**PIP, "version": "other"}],
                     [CANDIDATE, PIP, {"name": "extra", "version": "1", "vulns": []}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                assess_candidate(INVENTORY, {"dependencies": rows})
        for inventory in (INVENTORY.replace("0.1.0a10", "0.1.0a8"),
                          INVENTORY + "extra==1\n"):
            with self.assertRaises(ValueError):
                assess_candidate(inventory, {"dependencies": [CANDIDATE, PIP]})


if __name__ == "__main__":
    unittest.main()
