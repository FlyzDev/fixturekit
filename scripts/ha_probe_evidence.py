"""Record bounded, unsigned toolchain and candidate-lock evidence."""
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import sysconfig

if __package__:
    from .child_environment import child_environment
else:
    from child_environment import child_environment

ROOT = Path(__file__).resolve().parents[1]
MAX_TEXT = 16384


def tool_version(args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            env=child_environment(), check=True, timeout=15)
    if not result.stdout or len(result.stdout) > MAX_TEXT:
        raise ValueError("invalid tool version output")
    return result.stdout.decode("utf-8", errors="strict").strip()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evidence(output):
    inputs = ("examples/scenario/requirements-lab.txt",
              "examples/diff/requirements.txt",
              "requirements/candidates/ha-network.txt",
              "requirements/candidates/cosa.txt",
              "requirements/candidates/climate.txt",
              "requirements/locks/habluetooth-build.txt",
              "scripts/build_habluetooth_wheel.py",
              "scripts/build_pyric_wheel.py",
              "scripts/probe_ha_wheels.py",
              "scripts/ha_probe_evidence.py", "scripts/child_environment.py")
    revision = tool_version(["git", "-C", str(ROOT), "rev-parse", "HEAD"])
    compiler = tool_version(["cc", "--version"])
    result = {
        "schema_version": 1,
        "status": "observed-not-attested",
        "revision": revision,
        "platform": sys.platform,
        "architecture": platform.machine(),
        "os_release": platform.release(),
        "python": platform.python_version(),
        "python_abi": sysconfig.get_config_var("SOABI"),
        "uv": tool_version(["uv", "--version"]),
        "compiler": compiler,
        "input_sha256": {name: digest(ROOT / name) for name in inputs},
        "output_sha256": {name: digest(output / name) for name in
                          ("ha-network.txt", "cosa.txt", "climate.txt", "wheel-manifests.json")},
    }
    if sys.platform == "darwin":
        result["sdk_version"] = tool_version(["xcrun", "--show-sdk-version"])
    return result


def write_evidence(output):
    value = evidence(output)
    (output / "toolchain-evidence.json").write_text(
        json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return value
