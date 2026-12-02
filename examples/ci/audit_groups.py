"""Run a reviewed local configuration of disjoint fixture audit groups."""
import argparse
import json
from pathlib import Path, PurePosixPath
import re

from audit_tree import collect, linked, summarize
from iot_fixturekit.cli import read_json
from iot_fixturekit.policy import compile_policy

PROFILES = {"generic", "tuya", "kasa", "overkiz", "pyisyox", "plugwise"}
MAX_GROUPS = 16
MAX_TOTAL_FILES = 4096


def local_path(base, value):
    if (not isinstance(value, str) or not value or len(value) > 512
            or "\\" in value or ":" in value
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise ValueError("invalid relative path")
    path = base
    for part in PurePosixPath(value).parts:
        path = path / part
        if linked(path):
            raise ValueError("linked path component")
    return path


def prepare(config):
    data = read_json(config)
    if (not isinstance(data, dict) or set(data) != {"schema_version", "groups"}
            or type(data["schema_version"]) is not int or data["schema_version"] != 1
            or not isinstance(data["groups"], list)
            or not 1 <= len(data["groups"]) <= MAX_GROUPS):
        raise ValueError("invalid groups configuration")
    base = config.parent.resolve()
    prepared = []
    seen_ids, seen_files, roots = set(), set(), []
    policy_paths = set()
    for group in data["groups"]:
        if (not isinstance(group, dict)
                or not {"id", "root", "profile"} <= set(group)
                or not set(group) <= {"id", "root", "profile", "policy"}):
            raise ValueError("invalid group")
        name, profile = group["id"], group["profile"]
        if (not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,31}", name)
                or name in seen_ids or not isinstance(profile, str) or profile not in PROFILES):
            raise ValueError("invalid group identity")
        seen_ids.add(name)
        root = local_path(base, group["root"])
        for previous in roots:
            if root == previous or root in previous.parents or previous in root.parents:
                raise ValueError("overlapping group roots")
        roots.append(root)
        policy = None
        if "policy" in group:
            if profile == "plugwise":
                raise ValueError("policy not supported for XML")
            policy_path = local_path(base, group["policy"])
            policy = read_json(policy_path)
            compile_policy(policy)
            policy_paths.add(policy_path.resolve())
        files = collect(root, ".xml" if profile == "plugwise" else ".json")
        identities = {path.resolve() for path in files}
        if len(identities) != len(files) or seen_files & identities:
            raise ValueError("duplicate selected files")
        seen_files.update(identities)
        if len(seen_files) > MAX_TOTAL_FILES:
            raise ValueError("aggregate file limit")
        prepared.append((name, profile, files, policy))
    if (policy_paths | {config.resolve()}) & seen_files:
        raise ValueError("configuration or policy included in selection")
    return prepared


def run(config):
    prepared = prepare(config)
    reports = []
    code = 0
    for name, profile, files, policy in prepared:
        status, report = summarize(files, profile, policy=policy)
        reports.append({"id": name, **report})
        code = max(code, status)
    totals = {key: sum(report[key] for report in reports)
              for key in ("files", "clean", "with_findings", "invalid")}
    return code, {"schema_version": 1, "status": ("pass", "fail", "error")[code],
                  "totals": totals, "groups": reports}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("config", type=Path)
    args = parser.parse_args(argv)
    try:
        code, report = run(args.config)
    except (OSError, ValueError, TypeError, RecursionError, RuntimeError):
        code, report = 2, {"schema_version": 1, "status": "error",
                           "error": "invalid-group-configuration-or-selection"}
    print(json.dumps(report, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
