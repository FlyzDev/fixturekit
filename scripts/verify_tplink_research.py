"""Verify retained TP-Link research evidence against a trusted Git revision.

This checks recorded evidence, not execution authenticity or wheel bytes.
Use downloaded artifacts in a trusted, non-concurrently-modified directory.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

from audit_dependency_lock import assess, canonical, inventory_entries
from child_environment import child_environment
from tplink_research_manifest import FILES, NAME, SOURCE_FILES, LEGACY_FILES, LEGACY_SOURCE_FILES, STABLE_SOURCE_FILES
from tplink_trace import validate as validate_trace

ROOT = Path(__file__).resolve().parents[1]
LOCK = "examples/tplink-lifecycle/requirements-beta.txt"
STABLE_LOCK = "examples/tplink-lifecycle/requirements-stable.txt"
STABLE_VERSIONS = {"homeassistant": "2026.12.0", "pytest-homeassistant": "2026.12.0",
                   "iot-fixturekit": "0.1.0a9", "python-kasa": "0.13.0",
                   "av": "19.0.2", "pillow": "13.0.0"}
INPUTS = (
    "examples/scenario/requirements-lab.txt", "examples/diff/requirements.txt",
    "requirements/candidates/ha-network.txt", "requirements/candidates/cosa.txt",
    "requirements/candidates/climate.txt", "requirements/locks/habluetooth-build.txt",
    "scripts/build_habluetooth_wheel.py", "scripts/build_pyric_wheel.py",
    "scripts/probe_ha_wheels.py", "scripts/ha_probe_evidence.py",
    "scripts/child_environment.py",
)
SOURCES = {
    "habluetooth-7.2.2.tar.gz": "0ac541654962044c0d2ebb7a97c14675eb50db8a0c0cf9f8e253e9cd36bebb52",
    "PyRIC-0.1.6.3.tar.gz": "b539b01cafebd2406c00097f94525ea0f8ecd1dd92f7731f43eac0ef16c2ccc9",
    "pyturbojpeg-1.8.3.tar.gz": "c131591a3990cc57f45a8b2705d6261c25df913a19b1fe88de5e911dbe04a1d4",
}
MAX_BYTES = 512 * 1024
SCOPE = "research-only-tplink-switch"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("expected regular evidence file")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("evidence exceeds size limit")
    return raw


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def git_bytes(revision, name):
    return subprocess.check_output(["git", "-C", str(ROOT), "show", revision + ":" + name],
                                   env=child_environment(), timeout=15)


def locked_inventory(raw, platform):
    """Resolve only the fixed marker grammar used by this CPython pilot."""
    if platform not in ("linux", "darwin"):
        raise ValueError("unsupported research platform")
    environment = {"sys_platform": platform, "implementation_name": "cpython"}
    expected = {}
    pattern = re.compile(r"([a-zA-Z0-9_.-]+)==([^\s;]+)(?: ; (sys_platform|implementation_name) (==|!=) '([a-zA-Z0-9_]+)')?")
    for line in raw.decode("utf-8").splitlines():
        if not line or line[0].isspace() or line.startswith("#"):
            continue
        if not line.endswith(" " + chr(92)):
            raise ValueError("unexpected lock syntax")
        match = pattern.fullmatch(line[:-2])
        if not match:
            raise ValueError("unsupported lock marker")
        name, version, key, operator, value = match.groups()
        if key and (environment[key] == value) != (operator == "=="):
            continue
        name = canonical(name)
        if name in expected:
            raise ValueError("duplicate active lock pin")
        expected[name] = version
    if not expected:
        raise ValueError("empty active lock")
    return expected


def check_build_metadata(build, tools):
    """Check recorded wheel identities against the observed toolchain."""
    platform = tools["platform"]
    architecture = tools["architecture"]
    python = tools["python"]
    abi = tools["python_abi"]
    if (type(tools["schema_version"]) is not int or tools["schema_version"] != 1
            or tools["status"] != "observed-not-attested"
            or build["status"] != "research-only-observed-not-attested"
            or not re.fullmatch(r"3\.14\.[0-9]+", python)
            or int(python.rsplit(".", 1)[1]) < 2
            or not re.fullmatch(r"uv 0\.13\.12(?: \([^\r\n]+\))?", tools["uv"])):
        raise ValueError("unexpected research toolchain metadata")
    if platform == "linux" and architecture in ("x86_64", "aarch64"):
        native = "linux_" + architecture
        expected_abi = "cpython-314-" + architecture + "-linux-gnu"
    elif platform == "darwin" and architecture in ("arm64", "x86_64"):
        native = r"macosx_[0-9]+_[0-9]+_" + architecture
        expected_abi = "cpython-314-darwin"
    else:
        raise ValueError("unsupported recorded platform or architecture")
    if abi != expected_abi:
        raise ValueError("recorded Python ABI mismatch")
    outputs = tools["output_sha256"]
    if (set(outputs) != {"climate.txt", "cosa.txt", "ha-network.txt", "wheel-manifests.json"}
            or any(not re.fullmatch(r"[0-9a-f]{64}", h) for h in outputs.values())):
        raise ValueError("unexpected toolchain output digest metadata")
    filenames = {
        "habluetooth-7.2.2.tar.gz": r"habluetooth-7\.2\.2-cp314-cp314-" + native + r"\.whl",
        "PyRIC-0.1.6.3.tar.gz": r"pyric-0\.1\.6\.3-py2\.py3-none-any\.whl",
        "pyturbojpeg-1.8.3.tar.gz": r"pyturbojpeg-1\.8\.3-py3-none-any\.whl",
    }
    for name, pattern in filenames.items():
        wheel = build["wheels"][name]
        if (wheel["platform"] != platform or wheel["python"] != python
                or wheel["status"] != "candidate"
                or not re.fullmatch(pattern, wheel["wheel"])):
            raise ValueError("recorded wheel identity mismatch")
        if name != "habluetooth-7.2.2.tar.gz":
            if type(wheel["source_date_epoch"]) is not int or wheel["source_date_epoch"] != 1704067200:
                raise ValueError("recorded wheel build epoch mismatch")


def verify(directory, revision, *, legacy=False, legacy_eight=False, stable=False):
    if stable and (legacy or legacy_eight):
        raise ValueError("stable evidence requires schema 3")
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("expected full lowercase Git revision")
    directory = Path(directory)
    evidence_files = LEGACY_FILES if legacy or legacy_eight else FILES
    source_files = STABLE_SOURCE_FILES if stable else (LEGACY_SOURCE_FILES if legacy_eight else SOURCE_FILES)
    expected_files = evidence_files if legacy else evidence_files | {NAME}
    if directory.is_symlink() or not directory.is_dir() or {p.name for p in directory.iterdir()} != expected_files:
        raise ValueError("unexpected evidence directory inventory")
    files = {name: read(directory / name) for name in expected_files}
    def data(name):
        return json.loads(files[name], object_pairs_hook=unique_pairs)

    if not legacy:
        manifest = data(NAME)
        if (manifest["schema_version"] != (3 if stable else (1 if legacy_eight else 2)) or manifest["status"] != "observed-not-attested"
                or manifest["revision"] != revision
                or set(manifest["source_sha256"]) != set(source_files)
                or manifest["evidence_sha256"] != {name: digest(files[name]) for name in evidence_files}):
            raise ValueError("research manifest mismatch")
        for name in source_files:
            if manifest["source_sha256"][name] != digest(git_bytes(revision, name)):
                raise ValueError("pilot source digest mismatch")
    source = git_bytes(revision, STABLE_LOCK if stable else LOCK)
    scratch = files["tplink.txt"]
    build = data("build-evidence.json")
    if (build["original_lock_sha256"] != digest(source)
            or build["scratch_lock_sha256"] != digest(scratch)
            or set(build["wheels"]) != set(SOURCES)):
        raise ValueError("lock evidence mismatch")
    for name, old_hash in SOURCES.items():
        wheel = build["wheels"][name]
        new_hash = wheel["wheel_sha256"]
        old = ("--hash=sha256:" + old_hash).encode()
        if (wheel["source_sha256"] != old_hash or not re.fullmatch(r"[0-9a-f]{64}", new_hash)
                or new_hash == old_hash or source.count(old) != 1):
            raise ValueError("unexpected source substitution")
        source = source.replace(old, ("--hash=sha256:" + new_hash).encode())
    if source != scratch:
        raise ValueError("scratch lock differs beyond recorded substitutions")
    tools = data("ha-toolchain-evidence.json")
    if tools["revision"] != revision or set(tools["input_sha256"]) != set(INPUTS):
        raise ValueError("toolchain source inventory mismatch")
    for name in INPUTS:
        if tools["input_sha256"][name] != digest(git_bytes(revision, name)):
            raise ValueError("toolchain source digest mismatch")
    check_build_metadata(build, tools)
    inventory = files["inventory.txt"].decode("utf-8")
    if inventory_entries(inventory) != locked_inventory(scratch, tools["platform"]):
        raise ValueError("installed inventory differs from active lock")
    if stable and any(inventory_entries(inventory).get(k) != v for k, v in STABLE_VERSIONS.items()):
        raise ValueError("unexpected stable version inventory")
    audit = assess(inventory, data("advisories.json"))
    if audit["affected"] != 0:
        raise ValueError("known dependency findings")
    life = data("lifecycle.json")
    expected = {"schema_version": 1, "scope": SCOPE, "status": "pass", "exit_code": 0,
                "valid_counts": True, "tests": 1, "failures": 0, "errors": 0, "skipped": 0}
    if life != expected or any(type(life[k]) is not type(v) for k, v in expected.items()):
        raise ValueError("lifecycle result mismatch")
    execution = data("execution.json")
    if execution != {"status": "pass", "scope": SCOPE, "stage": "lifecycle", "audit": audit}:
        raise ValueError("execution result mismatch")
    if not legacy and not legacy_eight:
        validate_trace(data("switch-trace.json"))
    return {"integrity": "pass", "scope": SCOPE, "revision": revision,
            "files_checked": len(expected_files), "legacy": legacy or legacy_eight,
            "pilot_source_digests": 0 if legacy else len(source_files), "source_substitutions": len(SOURCES),
            "toolchain_input_digests": len(INPUTS), "audit": audit, "active_lock_inventory": "pass", "wheel_metadata": "pass",
            "lifecycle_tests": 1, "trace_observations": 0 if legacy or legacy_eight else 7, "attestation": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--revision", required=True)
    legacy = parser.add_mutually_exclusive_group()
    legacy.add_argument("--legacy-seven", action="store_true")
    legacy.add_argument("--legacy-eight", action="store_true")
    legacy.add_argument("--stable", action="store_true")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.directory, args.revision, legacy=args.legacy_seven, legacy_eight=args.legacy_eight, stable=args.stable), indent=2))
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        parser.exit(2, "TP-Link research evidence verification failed.\n")


if __name__ == "__main__":
    main()
