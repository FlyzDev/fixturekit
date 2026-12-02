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

    def test_single_file_har_template_uses_pinned_separate_checkouts(self):
        path = Path("examples/ci/fixture-audit-har-single.yml")
        workflow = yaml.safe_load(path.read_text())
        check(workflow, path.name)
        steps = workflow["jobs"]["fixture-audit"]["steps"]
        consumer, helper = (step["with"] for step in steps
                            if step.get("uses", "").startswith("actions/checkout@"))
        self.assertEqual(consumer, {"path": "consumer", "persist-credentials": False})
        self.assertEqual(helper, {
            "repository": "FlyzDev/fixturekit",
            "ref": "ddb8ac3d6d1a1f03703c4923669f01cfb2eb9aae",
            "path": "fixturekit-tools", "persist-credentials": False,
        })
        self.assertIn(helper["ref"], steps[2]["run"])
        self.assertEqual(steps[-1]["working-directory"], "consumer")
        self.assertIn("../fixturekit-tools/examples/ci/audit_har_tree.py", steps[-1]["run"])
        for path in ("tests", "tests/fixtures", "tests/fixtures/har"):
            self.assertIn("test ! -L " + path, steps[-1]["run"])
        self.assertIn("iot-fixturekit==0.1.0a10 --hash=sha256:9fd5b812c199084a924003c885a41a7294696a27bb3163d3d0e9f9e7e2edaf8b", steps[-2]["run"])
        hosted = yaml.safe_load(Path(".github/workflows/har-consumer.yml").read_text())
        check(hosted, "har-consumer.yml")
        acceptance = hosted["jobs"]["fixture-audit"]["steps"]
        self.assertEqual(acceptance[:5], steps[:5])
        self.assertEqual(acceptance[6], steps[5])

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
