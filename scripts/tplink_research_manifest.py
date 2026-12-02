"""Record exact pilot source and retained evidence hashes (unsigned)."""
import hashlib
import json
from pathlib import Path
import subprocess

from child_environment import child_environment

ROOT = Path(__file__).resolve().parents[1]
LEGACY_SOURCE_FILES = (
    ".github/workflows/tplink-lifecycle-research.yml",
    "examples/tplink-lifecycle/requirements-beta.in",
    "examples/tplink-lifecycle/requirements-beta.txt",
    "examples/tplink-lifecycle/test_tplink_lifecycle.py",
    "requirements/locks/audit-tools.in",
    "requirements/locks/audit-tools.txt",
    "scripts/install_audit_tools.py",
    "scripts/check_tool_lock_inputs.py",
    "scripts/prepare_tplink_candidate.py",
    "scripts/build_pyturbojpeg_wheel.py",
    "scripts/run_tplink_research.py",
    "scripts/summarize_tplink_trial.py",
    "scripts/audit_dependency_lock.py",
    "scripts/tplink_research_manifest.py",
    "scripts/verify_tplink_research.py",
)
SOURCE_FILES = LEGACY_SOURCE_FILES + ("scripts/tplink_trace.py",)
STABLE_SOURCE_FILES = SOURCE_FILES + (
    ".github/workflows/tplink-lifecycle-stable.yml",
    "examples/tplink-lifecycle/requirements-stable.in",
    "examples/tplink-lifecycle/requirements-stable.txt",
)
LEGACY_FILES = {"execution.json", "lifecycle.json", "inventory.txt", "advisories.json",
         "build-evidence.json", "ha-toolchain-evidence.json", "tplink.txt"}
FILES = LEGACY_FILES | {"switch-trace.json"}
NAME = "research-manifest.json"


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def snapshot(*, stable=False):
    revision = subprocess.check_output(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD"],
        env=child_environment(), timeout=15, text=True).strip()
    return {"revision": revision, "source_sha256": {
        name: digest((ROOT / name).read_bytes()) for name in (STABLE_SOURCE_FILES if stable else SOURCE_FILES)}}


def write_manifest(output, initial, *, stable=False):
    current = snapshot(stable=True) if stable else snapshot()
    if current != initial:
        raise ValueError("research inputs changed during execution")
    result = {"schema_version": 3 if stable else 2, "status": "observed-not-attested",
              **initial, "evidence_sha256": {
                  name: digest((output / name).read_bytes()) for name in sorted(FILES)}}
    with (output / NAME).open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
