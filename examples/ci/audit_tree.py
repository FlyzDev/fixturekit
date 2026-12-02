"""Audit a small reviewed fixture tree using the installed FixtureKit."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import stat
import sys
import xml.etree.ElementTree as ET

from iot_fixturekit.audit import audit_file, main as audit_main
from iot_fixturekit.cli import read_json
from iot_fixturekit.policy import compile_policy

MAX_FILES = 4096
MAX_ENTRIES = 20000


def linked(path):
    return path.is_symlink() or getattr(path, "is_junction", lambda: False)()


def walk_error(error):
    raise error


def collect(root, suffix):
    root = Path(root)
    if linked(root) or not root.is_dir():
        raise ValueError("invalid reviewed fixture root")
    files = []
    entries = 0
    for directory, dirs, names in os.walk(root, followlinks=False, onerror=walk_error):
        entries += len(dirs) + len(names)
        if entries > MAX_ENTRIES:
            raise ValueError("fixture tree entry limit")
        base = Path(directory)
        dirs[:] = sorted(name for name in dirs if not linked(base / name))
        for name in names:
            path = base / name
            if path.suffix.lower() != suffix:
                continue
            if linked(path) or not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError("nonregular fixture candidate")
            files.append(path)
            if len(files) > MAX_FILES:
                raise ValueError("fixture tree file limit")
    if not files:
        raise ValueError("empty fixture selection")
    return sorted(files, key=lambda p: p.relative_to(root).as_posix())


def summarize(files, profile, outcomes=None, policy=None):
    """Count outcomes without retaining input contents or per-file findings."""
    counts = {"clean": 0, "with_findings": 0, "invalid": 0}
    rules = Counter()
    for path in files:
        try:
            findings = audit_file(path, profile, policy=policy)
        except (OSError, ValueError, TypeError, RecursionError):
            counts["invalid"] += 1
            if outcomes is not None:
                outcomes.append(("error", ()))
            continue
        if findings:
            counts["with_findings"] += 1
            # One contribution per rule per file, not per matching line.
            file_rules = tuple(sorted({finding.rule for finding in findings}))
            rules.update(file_rules)
            if outcomes is not None:
                outcomes.append(("failure", file_rules))
        else:
            counts["clean"] += 1
            if outcomes is not None:
                outcomes.append(("pass", ()))
    code = 2 if counts["invalid"] else 1 if counts["with_findings"] else 0
    report = {"schema_version": 1, "profile": profile,
              "status": ("pass", "fail", "error")[code],
              "files": len(files), **counts,
              "files_by_rule": dict(sorted(rules.items()))}
    return code, report


def write_junit(path, profile, outcomes):
    """Use only fixture ordinals and fixed audit rule IDs in test cases."""
    suite = ET.Element("testsuite", name="fixturekit-" + profile,
                       tests=str(len(outcomes)),
                       failures=str(sum(status == "failure" for status, _ in outcomes)),
                       errors=str(sum(status == "error" for status, _ in outcomes)),
                       skipped="0")
    for index, (status, rules) in enumerate(outcomes, 1):
        case = ET.SubElement(suite, "testcase", classname="fixturekit." + profile,
                             name="fixture-" + str(index))
        if status == "failure":
            ET.SubElement(case, "failure", message="audit-findings").text = ", ".join(rules)
        elif status == "error":
            ET.SubElement(case, "error", message="invalid-or-unreadable-fixture")
    with path.open("xb") as handle:
        ET.ElementTree(suite).write(handle, encoding="utf-8", xml_declaration=True)


def emit_summary(report, code, github_summary=False, junit=None, outcomes=None):
    """Emit aggregate JSON and optionally append a path-free Actions summary."""
    print(json.dumps(report, sort_keys=True))
    if junit is not None:
        try:
            write_junit(junit, report["profile"], outcomes)
        except (OSError, ValueError):
            print('{"error":"junit-write-failed"}', file=sys.stderr)
            return 2
    if github_summary:
        try:
            target = os.environ["GITHUB_STEP_SUMMARY"]
            if not target:
                raise ValueError("empty summary path")
            lines = ["## FixtureKit audit", "",
                     "Profile: " + report["profile"],
                     "Status: " + report["status"], ""]
            if "error" in report:
                lines.append("Placeholder policy invalid." if report["error"] == "invalid-placeholder-policy"
                             else "Fixture selection invalid or empty.")
            else:
                lines.extend(["| Result | Files |", "| --- | ---: |",
                              "| Total | " + str(report["files"]) + " |",
                              "| Clean | " + str(report["clean"]) + " |",
                              "| With findings | " + str(report["with_findings"]) + " |",
                              "| Invalid | " + str(report["invalid"]) + " |"])
            with open(target, "a", encoding="utf-8") as handle:
                handle.write("\n".join(lines) + "\n\n")
        except (OSError, KeyError, ValueError):
            print('{"error":"github-summary-write-failed"}', file=sys.stderr)
            return 2
    return code


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--profile", default="generic",
                        choices=("generic", "tuya", "kasa", "overkiz", "pyisyox", "plugwise"))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--list-only", action="store_true",
                        help="print local relative file paths instead of auditing; not for public CI logs")
    mode.add_argument("--summary", action="store_true",
                      help="emit a path-free aggregate JSON report instead of per-file rows")
    parser.add_argument("--github-summary", action="store_true",
                        help="append aggregate counts to GITHUB_STEP_SUMMARY (requires --summary)")
    parser.add_argument("--junit", type=Path,
                        help="write new path-free JUnit XML file (requires --summary)")
    parser.add_argument("--policy", type=Path,
                        help="explicit reviewed JSON placeholder policy, shared by selected fixtures")
    args = parser.parse_args(argv)
    if args.policy is not None and (args.list_only or args.profile == "plugwise"):
        parser.error("--policy requires JSON audit mode")
    if args.junit is not None and not args.summary:
        parser.error("--junit requires --summary")
    if args.github_summary and not args.summary:
        parser.error("--github-summary requires --summary")
    policy = None
    if args.policy is not None:
        try:
            policy = read_json(args.policy)
            compile_policy(policy)
        except (OSError, ValueError, TypeError, RecursionError):
            if args.summary:
                return emit_summary({"schema_version": 1, "profile": args.profile,
                                     "status": "error", "error": "invalid-placeholder-policy"},
                                    2, args.github_summary, args.junit, [("error", ())])
            print('{"error":"invalid-placeholder-policy"}')
            return 2
    try:
        files = collect(args.root, ".xml" if args.profile == "plugwise" else ".json")
        if args.policy is not None and args.policy.resolve() in {path.resolve() for path in files}:
            raise ValueError("policy must be outside selected fixtures")
    except (OSError, ValueError):
        if args.summary:
            return emit_summary({"schema_version": 1, "profile": args.profile,
                                 "status": "error", "error": "invalid-or-empty-fixture-tree"},
                                2, args.github_summary, args.junit, [("error", ())])
        else:
            print('{"error":"invalid-or-empty-fixture-tree"}')
        return 2
    if args.summary:
        outcomes = [] if args.junit is not None else None
        code, report = summarize(files, args.profile, outcomes, policy)
        return emit_summary(report, code, args.github_summary, args.junit, outcomes)
    if args.list_only:
        for index, path in enumerate(files, 1):
            print(json.dumps({"file_index": index,
                              "relative_path": path.relative_to(args.root).as_posix()}, ensure_ascii=True))
        return 0
    # A single call preserves globally ordered ordinals and exit-code precedence.
    # The separator prevents a filename beginning with "-" becoming an option.
    options = ["--profile", args.profile]
    if args.policy is not None:
        options.extend(["--policy", str(args.policy)])
    return audit_main([*options, "--", *map(str, files)])


if __name__ == "__main__":
    raise SystemExit(main())
