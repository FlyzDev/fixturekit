"""Check expected distribution members without extracting or printing payloads."""
import argparse
import tarfile
import zipfile
from pathlib import Path

REQUIRED_SOURCE = {
    "scripts/normalize_sdist.py", "tests/test_normalize_sdist.py",
    "THREAT_MODEL.md", "COMPATIBILITY.md", "BETA_READINESS.md",
    "RESOURCE_MEASUREMENTS.md", "ROADMAP.md", "scripts/measure_resources.py",
    "scripts/check_precommit.py", "tests/test_seeded_projection.py", "tests/test_failure_contract.py",
    "README.md", "pyproject.toml", "SECURITY.md", "LICENSE", "QUICKSTART.md", "CONTRIBUTING.md", ".pre-commit-hooks.yaml",
    "examples/synthetic-tuya-diagnostics.json", "tests/golden/cz_DemoPlug01.json",
    "scripts/survey_core.py", "scripts/map_dependencies.py", "scripts/check_distribution.py",
    "integration_tests/test_pytest_plugin.py",
    "examples/pilot/plugwise-style-domain.xml",
    "examples/pilot/KASA.md", "examples/pilot/PYISYOX.md", "examples/pilot/PLUGWISE.md",
    "examples/pilot/kasa-style-fixture.json", "examples/pilot/pyisyox-style-response.json",
    "examples/pilot/MIXED_EVENTS.md", "examples/pilot/mixed-events.json",
    "examples/pilot/mixed-events-policy.json", "tests/test_uri_credentials.py",
}
REQUIRED_WHEEL = {
    "iot_fixturekit/__init__.py", "iot_fixturekit/audit.py",
    "iot_fixturekit/cli.py", "iot_fixturekit/core.py",
    "iot_fixturekit/policy.py", "iot_fixturekit/pytest_plugin.py",
    "iot_fixturekit/tuya.py", "iot_fixturekit/plugwise.py",
}


def validate(directory):
    wheels = list(directory.glob("*.whl"))
    sources = list(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError("expected exactly one wheel and one source archive")
    with zipfile.ZipFile(wheels[0]) as archive:
        names = set(archive.namelist())
        if not any(n.endswith(".dist-info/licenses/LICENSE") for n in names):
            raise ValueError("missing wheel license")
        if not REQUIRED_WHEEL <= names:
            raise ValueError("missing wheel members")
        if any(not (name.startswith("iot_fixturekit/") or
                    name.split("/")[0].endswith(".dist-info")) for name in names):
            raise ValueError("unexpected wheel member")
    with tarfile.open(sources[0], "r:gz") as archive:
        names = set()
        for member in archive.getmembers():
            parts = member.name.split("/")
            if member.name.startswith("/") or ".." in parts or not (member.isfile() or member.isdir()):
                raise ValueError("unsafe source archive member")
            if len(parts) > 1:
                names.add("/".join(parts[1:]))
        if not REQUIRED_SOURCE <= names:
            raise ValueError("missing source archive members")
        if any(name.split("/")[0] in {"docs", "research", "raw"} or
               "raw" in name.split("/") or name.endswith(".private.json") for name in names):
            raise ValueError("private source archive member")
    return len(REQUIRED_WHEEL), len(REQUIRED_SOURCE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    wheel, source = validate(args.directory)
    print(f"Distribution check PASS: {wheel} required wheel and {source} required source members")
