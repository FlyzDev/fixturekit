"""One-command runner for bundled synthetic climate scenarios."""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

if __package__:
    from .catalog import CATALOG, public_catalog
    from .migrate_harness import REVISION, migrate
else:
    from catalog import CATALOG, public_catalog
    from migrate_harness import REVISION, migrate

HERE = Path(__file__).resolve().parent
UPSTREAM = "https://github.com/stacknoise/hass-test-data-creator.git"
VERSIONS = {
    "homeassistant": "2026.11.3",
    "pytest-homeassistant": "2026.11.3",
    "Pillow": "13.0.0",
    "iot-fixturekit": "0.1.0a9",
    "vcrpy": "9.4.2",
    "deepdiff": "9.2.1",
    "cachebox": "6.2.11",
    "orderly-set": "5.5.0",
}
MAX_REPORT = 1024 * 1024



def run_command(args, cwd, timeout, env=None):
    return subprocess.run(
        args, cwd=cwd, timeout=timeout, env=env,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, check=False,
    ).returncode


class ReportEncodingError(ValueError):
    """Only UTF-8 JUnit reports are accepted."""


def report_text(raw):
    # pytest emits UTF-8. Inspect decoded text before the XML parser can
    # auto-detect a different encoding and bypass the DTD guard.
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ReportEncodingError("invalid-report-encoding") from None
    if "\x00" in text:
        raise ReportEncodingError("invalid-report-encoding")
    return text


def test_result(path, returncode, expected):
    """Accept only complete JUnit reports with the exact expected case count."""
    if returncode not in (0, 1):
        return {"status": "error", "reason": "test-runner-error"}
    try:
        with path.open("rb") as handle:
            raw = handle.read(MAX_REPORT + 1)
        if len(raw) > MAX_REPORT:
            raise ValueError
        text = report_text(raw)
        if "<!DOCTYPE" in text.upper():
            raise ValueError
        root = ET.fromstring(text)
        cases = root.findall(".//testcase")
        if root.tag not in ("testsuite", "testsuites") or len(cases) != expected:
            raise ValueError
        failed = sum(case.find("failure") is not None or case.find("error") is not None
                     for case in cases)
        skipped = sum(case.find("skipped") is not None for case in cases)
        passed = expected - failed - skipped
        if passed < 0:
            raise ValueError
    except (OSError, ValueError, ET.ParseError):
        return {"status": "error", "reason": "invalid-or-incomplete-report"}
    ok = returncode == 0 and passed == expected
    return {"status": "pass" if ok else "fail", "tests": expected,
            "passed": passed, "failed": failed, "skipped": skipped}


def run_tests(cwd, target, report_path, expected, *, contract=False):
    # Initialize HA's httpx alias before importing pytest or its plugins.
    # The fixed climate scenarios need the official harness, asyncio, socket and freezer fixtures.
    env = {name: value for name, value in os.environ.items()
           if not name.upper().startswith("PYTEST_")}
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    args = [sys.executable, "-m", "pytest"] if contract else [
        sys.executable, "-c", "import homeassistant; import pytest; raise SystemExit(pytest.main())",
        "-p", "pytest_homeassistant.bootstrap", "-p", "pytest_asyncio.plugin",
        "-p", "pytest_socket", "-p", "pytest_freezer",
    ]
    code = run_command(
        args + [target, "-q", "--junitxml", str(report_path)],
        cwd, 90, env,
    )
    return test_result(report_path, code, expected)


def prepare_scenario(upstream, scenario):
    if scenario not in CATALOG:
        raise ValueError("unsupported scenario")
    target = upstream / "tests" / "fixturekit_scenario"
    target.mkdir()
    (target / "__init__.py").touch()
    for name in ("scenario_contract.py", scenario + ".json", "test_combined_scenario.py"):
        shutil.copyfile(HERE / name, target / name)
    shutil.copyfile(HERE.parent / "diff" / "compare.py", target / "compare.py")
    return target


def execute(scenario="climate-recovery"):
    if scenario not in CATALOG:
        raise ValueError("unsupported scenario")
    entry = CATALOG[scenario]
    result = {"schema_version": 1, "scenario": scenario, "status": "error",
              "stages": []}
    stages = result["stages"]

    def stage(name, **data):
        stages.append({"name": name, **data})

    active = "environment"
    try:
        if sys.version_info < (3, 14, 2) or sys.version_info[:2] != (3, 14):
            raise ValueError
        if any(version(name) != pin for name, pin in VERSIONS.items()):
            raise ValueError
        stage(active, status="pass")
        with tempfile.TemporaryDirectory(prefix="fixturekit-lab-") as directory:
            root = Path(directory)
            active = "contract"
            checked = run_tests(HERE, entry.contract_test, root / "contract.xml", entry.contract_count, contract=True)
            stage(active, **checked)
            if checked["status"] != "pass":
                result["status"] = checked["status"]
                return result
            active = "upstream"
            upstream = root / "upstream"
            if run_command(["git", "clone", "--depth", "1", "--branch", "v1.2.1",
                            UPSTREAM, str(upstream)], root, 120):
                raise ValueError
            rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=upstream,
                                 capture_output=True, text=True, timeout=10, check=True)
            if rev.stdout.strip() != REVISION:
                raise ValueError
            migrate(upstream)
            stage(active, status="pass")
            active = "integration"
            prepare_scenario(upstream, scenario)
            checked = run_tests(upstream, "tests/fixturekit_scenario/test_combined_scenario.py::" + entry.combined_test,
                                root / "integration.xml", entry.integration_count)
            stage(active, **checked)
            result["status"] = checked["status"]
    except (OSError, ValueError, subprocess.SubprocessError, ImportError):
        result["status"] = "error"
        stage(active, status="error", reason="stage-execution-failed")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", choices=CATALOG, default="climate-recovery")
    parser.add_argument("--list", action="store_true", help="List bundled scenarios without running tests")
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps(public_catalog(), indent=2))
        return 0
    result = execute(args.scenario)
    print(json.dumps(result, indent=2))
    return {"pass": 0, "fail": 1, "error": 2}[result["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
