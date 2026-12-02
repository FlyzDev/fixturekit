"""Repository-only negative policy checks (not part of the installed Core)."""
from pathlib import Path
import unittest
import yaml
from check_workflow_policy import check


class WorkflowPolicyTests(unittest.TestCase):
    def reject(self, name, mutate):
        value = yaml.safe_load((Path(".github/workflows") / name).read_text())
        mutate(value)
        with self.assertRaises(ValueError):
            check(value, name)

    def test_reject_unsafe_general_workflow_changes(self):
        for change in (
            lambda d: d.update(permissions={"contents": "write"}),
            lambda d: d[True].append("pull_request_target"),
            lambda d: d["jobs"]["tests"].update(permissions={"id-token": "write"}),
            lambda d: d["jobs"]["tests"]["steps"][0].update(uses="actions/checkout@v4"),
            lambda d: d["jobs"]["tests"]["steps"][0]["with"].update({"persist-credentials": True}),
        ):
            with self.subTest(change=change):
                self.reject("tests.yml", change)

    def test_optional_push_exclusions_remain_narrow(self):
        status_paths = {
            "BETA_READINESS.md", "BETA_WORKLIST.md", "PROJECT_STATUS.md",
            "ROADMAP.md", "PILOT.md", "REVIEW_GUIDE.md",
            "examples/studio/WINDOWS_INVENTORY.md",
            "examples/studio/WINDOWS_PROTOTYPE.md",
        }
        native_notes = {
            "!examples/studio/WINDOWS_INVENTORY.md",
            "!examples/studio/WINDOWS_PROTOTYPE.md",
        }
        for name in ("diff-example.yml", "replay-example.yml"):
            with self.subTest(workflow=name):
                triggers = yaml.safe_load(
                    (Path(".github/workflows") / name).read_text()
                )[True]
                self.assertEqual(set(triggers["push"]), {"paths-ignore"})
                self.assertEqual(set(triggers["push"]["paths-ignore"]), status_paths)
                self.assertIsNone(triggers["pull_request"])
                self.assertIsNone(triggers["workflow_dispatch"])
        for name in ("ha-wheel-probe.yml", "network-chaos.yml",
                     "shared-scenario.yml", "studio-report.yml"):
            with self.subTest(workflow=name):
                triggers = yaml.safe_load(
                    (Path(".github/workflows") / name).read_text()
                )[True]
                self.assertEqual(set(triggers["push"]), {"paths"})
                self.assertEqual(set(triggers["pull_request"]), {"paths"})
                push = triggers["push"]["paths"]
                self.assertEqual(set(push[-2:]), native_notes)
                self.assertEqual(push[:-2], triggers["pull_request"]["paths"])
                self.assertIn(".github/workflows/" + name, push[:-2])
                self.assertIsNone(triggers["workflow_dispatch"])

    def test_reject_publication_gate_changes(self):
        for change in (
            lambda d: d[True].update({"push": None}),
            lambda d: d["jobs"]["publish"].pop("environment"),
            lambda d: d["jobs"]["publish"].pop("needs"),
            lambda d: d["jobs"]["publish"]["permissions"].update({"contents": "write"}),
            lambda d: d["jobs"]["verify-release"].pop("if"),
        ):
            with self.subTest(change=change):
                self.reject("publish-pypi.yml", change)


if __name__ == "__main__":
    unittest.main()
