"""Fixed synthetic climate diagnostic; emit counts and allowlisted categories only."""
import json
import io
import subprocess
import sys
import xml.etree.ElementTree as ET

from . import run_lab
from examples.studio import run_all

TOKENS = (
    "AssertionError", "AttributeError", "ImportError", "ModuleNotFoundError",
    "NotImplementedError", "OSError", "PermissionError", "RuntimeError",
    "TimeoutError", "TypeError", "ValueError", "WinError", "ConnectionError",
    "FileNotFoundError", "UnicodeDecodeError", "SystemExit",
    "Event loop is closed", "event loop policy", "add_reader", "add_signal_handler",
    "socketpair", "AF_UNIX", "WindowsSelectorEventLoop", "WindowsProactorEventLoop",
    "Task was destroyed", "unclosed", "not supported",
    "Detected non stopped instances", "aborting test run", "INTERNALERROR",
    "pytest.exit", "Fatal Python error", "ERROR collecting", "conftest",
)


def inspect_report(path, code, expected):
    result = {"exit_code": code, "expected_cases": expected}
    try:
        with path.open("rb") as handle:
            raw = handle.read(run_lab.MAX_REPORT + 1)
    except OSError:
        return {**result, "report": "unreadable"}
    if len(raw) > run_lab.MAX_REPORT:
        return {**result, "report": "oversized"}
    try:
        text = run_lab.report_text(raw)
    except run_lab.ReportEncodingError:
        return {**result, "report": "invalid-encoding"}
    if "<!DOCTYPE" in text.upper():
        return {**result, "report": "doctype-rejected"}
    try:
        root = ET.fromstring(text)
    except ET.ParseError:
        return {**result, "report": "malformed"}
    if root.tag not in ("testsuite", "testsuites"):
        return {**result, "report": "unexpected-root"}
    cases = root.findall(".//testcase")
    errors = [item for case in cases for item in case if item.tag in ("error", "failure")]
    text = " ".join((item.get("message", "") + " " + (item.text or "")) for item in errors)
    identities = {(case.get("classname"), case.get("name")) for case in cases}
    return {**result, "report": "parsed", "cases": len(cases),
            "unique_case_identities": len(identities),
            "errors": sum(item.tag == "error" for item in errors),
            "failures": sum(item.tag == "failure" for item in errors),
            "skipped": sum(case.find("skipped") is not None for case in cases),
            "categories": [token for token in TOKENS if token.lower() in text.lower()]}


def main():
    original = run_lab.test_result
    original_command = run_lab.run_command
    observations = []
    commands = []

    def observe_command(args, cwd, timeout, env=None):
        if args[:3] != [sys.executable, "-m", "pytest"]:
            return original_command(args, cwd, timeout, env)
        out = io.BytesIO()
        try:
            code = run_all.command(args, cwd, env, out, timeout, merge_stderr=True)
        except run_all.ExecutionError as exc:
            commands.append({"capture": str(exc)})
            raise ValueError("diagnostic capture limit") from None
        except subprocess.TimeoutExpired:
            commands.append({"capture": "child-timeout"})
            raise
        text = out.getvalue().decode("utf-8", errors="replace").lower()
        commands.append({"exit_code": code, "capture": "complete",
                         "categories": [token for token in TOKENS if token.lower() in text]})
        return code

    def observe(path, code, expected):
        observations.append(inspect_report(path, code, expected))
        return original(path, code, expected)

    run_lab.test_result = observe
    run_lab.run_command = observe_command
    try:
        result = run_lab.execute("climate-recovery")
    finally:
        run_lab.test_result = original
        run_lab.run_command = original_command
    print(json.dumps({"diagnostic": observations, "commands": commands, "scenario": result}, indent=2))
    # Keep the normal acceptance status; do not turn a failed run green.
    return {"pass": 0, "fail": 1, "error": 2}[result["status"]]


if __name__ == "__main__":
    sys.exit(main())
