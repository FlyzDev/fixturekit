"""Keep the read-only rehearsal identical to the real verification job."""
from pathlib import Path
import unittest

import yaml
from check_workflow_policy import check

ROOT = Path(__file__).resolve().parents[1] / ".github/workflows"


class RehearsalTests(unittest.TestCase):
    def test_exact_verification_job_only(self):
        source = yaml.safe_load((ROOT / "publish-pypi.yml").read_text(encoding="utf-8"))
        rehearsal = yaml.safe_load((ROOT / "verify-published-release.yml").read_text(encoding="utf-8"))
        check(rehearsal, "verify-published-release.yml")
        self.assertEqual(rehearsal.get("on", rehearsal.get(True)), {"workflow_dispatch": None})
        self.assertEqual(rehearsal["jobs"], {"verify-release": source["jobs"]["verify-release"]})
        self.assertNotIn("environment", rehearsal["jobs"]["verify-release"])
        self.assertNotIn("permissions", rehearsal["jobs"]["verify-release"])
        self.assertFalse(any("pypi-publish@" in step.get("uses", "")
                             for step in rehearsal["jobs"]["verify-release"]["steps"]))


if __name__ == "__main__":
    unittest.main()
