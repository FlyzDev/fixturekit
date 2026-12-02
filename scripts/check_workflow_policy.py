"""Validate repository workflow policy; requires PyYAML (CI tool only)."""
from pathlib import Path
import re
import sys

import yaml


def check(data, name):
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), dict):
        raise ValueError("invalid workflow")
    if data.get("permissions") != {"contents": "read"}:
        raise ValueError("workflow must default to read-only contents")
    triggers = data.get("on", data.get(True))
    if isinstance(triggers, str):
        triggers = [triggers]
    if not isinstance(triggers, (list, dict)):
        raise ValueError("invalid triggers")
    if "pull_request_target" in triggers:
        raise ValueError("pull_request_target is outside project policy")
    publishing = name == "publish-pypi.yml"
    if publishing and set(triggers) != {"workflow_dispatch"}:
        raise ValueError("publication must be manual")
    if publishing:
        jobs = data["jobs"]
        if set(jobs) != {"verify-release", "publish"}:
            raise ValueError("unexpected publication jobs")
        if jobs["verify-release"].get("if") != "github.repository == 'FlyzDev/fixturekit' && github.ref == 'refs/heads/main'":
            raise ValueError("publication repository/ref guard missing")
    for job_name, job in data["jobs"].items():
        permitted = publishing and job_name == "publish"
        if permitted:
            if (job.get("permissions") != {"id-token": "write"}
                    or job.get("environment") != "pypi"
                    or job.get("needs") != "verify-release"):
                raise ValueError("publication gate missing")
        elif job.get("permissions", {"contents": "read"}) != {"contents": "read"}:
            raise ValueError("unexpected job permissions")
        for step in [job, *job.get("steps", [])]:
            if "uses" not in step:
                continue
            action = step["uses"]
            if not isinstance(action, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}", action):
                raise ValueError("action must use a full commit SHA")
            if action.startswith("actions/checkout@") and step.get("with", {}).get("persist-credentials") is not False:
                raise ValueError("checkout credentials must not persist")


def main():
    for path in sorted(Path(".github/workflows").glob("*.yml")):
        check(yaml.safe_load(path.read_text(encoding="utf-8")), path.name)
        print(path.name, "PASS")


if __name__ == "__main__":
    sys.exit(main())
