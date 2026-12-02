"""Check expected distribution members without extracting or printing payloads."""
import argparse
import base64
import csv
import hashlib
import io
import re
import stat
import tarfile
import zipfile
from pathlib import Path

REQUIRED_SOURCE = {
    "ALPHA9_CANDIDATE.md", "tests/test_projection_resources.py",
    "ALPHA10_CANDIDATE.md", "tests/test_har_audit.py",
    "examples/ci/audit_tree.py", "examples/ci/audit_groups.py",
    "examples/ci/test_audit_tree.py", "examples/ci/test_audit_groups.py",
    "examples/ci/fixture-audit-groups.yml", "examples/ci/PORTABLE.md",
    "examples/ci/mixed-fixtures/fixturekit.json",
    "scripts/export_group_consumer.py", "scripts/test_export_group_consumer.py",
    "examples/plugwise-parser/domain.xml", "examples/plugwise-parser/README.md",
    "examples/plugwise-parser/test_consumer.py", "examples/plugwise-parser/requirements.txt",
    "examples/plugwise-parser/requirements.in",
    "scripts/normalize_sdist.py", "tests/test_normalize_sdist.py",
    "DISTRIBUTION_REVIEW.md", "tests/test_check_distribution.py",
    "THREAT_MODEL.md", "COMPATIBILITY.md", "BETA_READINESS.md",
    "RESOURCE_MEASUREMENTS.md", "ROADMAP.md", "scripts/measure_resources.py",
    "scripts/check_precommit.py", "tests/test_seeded_projection.py", "tests/test_failure_contract.py",
    "README.md", "pyproject.toml", "SECURITY.md", "LICENSE", "QUICKSTART.md", "CONTRIBUTING.md", ".pre-commit-hooks.yaml",
    "examples/synthetic-tuya-diagnostics.json", "tests/golden/cz_DemoPlug01.json",
    "scripts/survey_core.py", "scripts/map_dependencies.py", "scripts/check_distribution.py",
    "integration_tests/test_pytest_plugin.py",
    "tests/test_file_boundaries.py", "tests/test_json_parse_limits.py",
    "tests/test_audit_resources.py", "BETA_WORKLIST.md", "ALPHA8_CANDIDATE.md",
    "examples/pilot/plugwise-style-domain.xml",
    "examples/pilot/KASA.md", "examples/pilot/PYISYOX.md", "examples/pilot/PLUGWISE.md",
    "examples/pilot/kasa-style-fixture.json", "examples/pilot/pyisyox-style-response.json",
    "examples/pilot/MIXED_EVENTS.md", "examples/pilot/mixed-events.json",
    "examples/pilot/mixed-events-policy.json", "tests/test_uri_credentials.py",
}
REQUIRED_WHEEL = {
    "iot_fixturekit/__init__.py", "iot_fixturekit/audit.py",
    "iot_fixturekit/_files.py",
    "iot_fixturekit/cli.py", "iot_fixturekit/core.py",
    "iot_fixturekit/policy.py", "iot_fixturekit/pytest_plugin.py",
    "iot_fixturekit/tuya.py", "iot_fixturekit/plugwise.py",
}


MAX_BYTES = 16 * 1024 * 1024
MAX_MEMBERS = 2048
METADATA = {"licenses/LICENSE", "METADATA", "WHEEL", "entry_points.txt", "top_level.txt", "RECORD"}


def safe_name(name):
    return (type(name) is str and not any(part in ("", ".", "..") for part in name.split("/"))
            and not any(c in name for c in ("\\", ":", "\x00")))


def wheel_contents(path, stem):
    metadata = stem + ".dist-info/"
    expected = REQUIRED_WHEEL | {metadata + name for name in METADATA}
    with zipfile.ZipFile(path) as archive:
        members = archive.infolist()
        names = {m.filename for m in members}
        if (len(members) != len(names) or names != expected or len(members) > MAX_MEMBERS
                or sum(m.file_size for m in members) > MAX_BYTES):
            raise ValueError("unexpected wheel inventory")
        for m in members:
            mode = stat.S_IFMT(m.external_attr >> 16)
            if not safe_name(m.filename) or m.is_dir() or mode not in (0, stat.S_IFREG):
                raise ValueError("unsupported wheel member")
        data = {name: archive.read(name) for name in names}
    record = metadata + "RECORD"
    rows = list(csv.reader(io.StringIO(data[record].decode("utf-8"), newline="")))
    if (any(len(row) != 3 for row in rows) or len(rows) != len(names)
            or {row[0] for row in rows} != names):
        raise ValueError("invalid wheel RECORD inventory")
    for name, digest, length in rows:
        if name == record:
            if digest or length:
                raise ValueError("invalid RECORD self entry")
            continue
        actual = base64.urlsafe_b64encode(hashlib.sha256(data[name]).digest()).decode("ascii").rstrip("=")
        if digest != "sha256=" + actual or length != str(len(data[name])):
            raise ValueError("wheel RECORD mismatch")
    return {name: data[name] for name in REQUIRED_WHEEL}, data[metadata + "licenses/LICENSE"]


def source_contents(path, stem):
    names = set()
    directories = set()
    contents = {}
    total = 0
    with tarfile.open(path, "r:gz") as archive:
        for index, member in enumerate(archive):
            name = member.name
            parts = name.split("/")
            if (index >= MAX_MEMBERS or name in names or not safe_name(name)
                    or parts[0] != stem or member.type not in (tarfile.REGTYPE, tarfile.DIRTYPE)
                    or member.size < 0 or (member.isdir() and member.size != 0)):
                raise ValueError("unsupported source archive member")
            if index == 0 and (name != stem or not member.isdir()):
                raise ValueError("invalid source root")
            if len(parts) > 1 and "/".join(parts[:-1]) not in directories:
                raise ValueError("missing source parent directory")
            relative = "/".join(parts[1:])
            if (parts[1:2] and parts[1] in {"docs", "research", "raw"}
                    or "raw" in parts[1:] or relative.endswith(".private.json")):
                raise ValueError("private source archive member")
            names.add(name)
            total += member.size
            if total > MAX_BYTES:
                raise ValueError("source archive payload limit")
            if member.isdir():
                directories.add(name)
            else:
                with archive.extractfile(member) as handle:
                    contents[relative] = handle.read()
    if not REQUIRED_SOURCE <= set(contents):
        raise ValueError("missing source archive members")
    return contents


def validate(directory):
    wheels = list(directory.glob("*.whl"))
    sources = list(directory.glob("*.tar.gz"))
    if len(wheels) != 1 or len(sources) != 1:
        raise ValueError("expected exactly one wheel and one source archive")
    stem = sources[0].name[:-7]
    if not re.fullmatch(r"iot_fixturekit-[0-9][A-Za-z0-9.]*", stem):
        raise ValueError("unexpected source distribution name")
    if wheels[0].name != stem + "-py3-none-any.whl":
        raise ValueError("distribution names disagree")
    if any(p.stat().st_size > MAX_BYTES for p in (*wheels, *sources)):
        raise ValueError("distribution size limit")
    wheel, license_bytes = wheel_contents(wheels[0], stem)
    source = source_contents(sources[0], stem)
    source_runtime = {name[4:]: data for name, data in source.items()
                      if name.startswith("src/iot_fixturekit/")}
    if source_runtime != wheel or source["LICENSE"] != license_bytes:
        raise ValueError("wheel and source contents disagree")
    return len(REQUIRED_WHEEL), len(REQUIRED_SOURCE)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    wheel, source = validate(args.directory)
    print(f"Distribution check PASS: {wheel} required wheel and {source} required source members")
