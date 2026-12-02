"""Build fixed upstream candidate wheels locally and prepare scratch HA locks."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request

import build_habluetooth_wheel as hab
import build_pyric_wheel as pyric
from ha_probe_evidence import write_evidence

if __package__:
    from .child_environment import child_environment
else:
    from child_environment import child_environment

ROOT = Path(__file__).resolve().parents[1]
SOURCES = (hab, pyric)


DIRECT_INPUTS = {
    "climate": ("examples/scenario/requirements-lab.txt", ("homeassistant==2026.11.3", "pillow==13.0.0")),
    "cosa": ("examples/diff/requirements.txt", ("homeassistant==2026.11.3",)),
    "ha-network": (None, ("iot-fixturekit==0.1.0a9", "python-kasa==0.13.0", "homeassistant==2026.11.3")),
}


def check_direct_pins(name, raw):
    source, extra = DIRECT_INPUTS[name]
    pins = (ROOT / source).read_text(encoding="utf-8").splitlines() if source else []
    pins = [line.strip() for line in pins if line.strip() and not line.lstrip().startswith("#")]
    pins.extend(extra)
    locked = set(re.findall(r"^([a-zA-Z0-9_.-]+==[^\s;\\]+)\s+\\$", raw, re.M))
    if not all(pin.lower() in locked for pin in pins):
        raise ValueError("candidate direct pins do not match lock")


def fetch_source(module, directory):
    name = "habluetooth" if module is hab else "pyric"
    version = "7.2.2" if module is hab else "0.1.6.3"
    with urllib.request.urlopen(f"https://pypi.org/pypi/{name}/{version}/json", timeout=30) as response:
        metadata = json.load(response)
    matches = [item for item in metadata["urls"] if item["filename"] == module.SOURCE_NAME
               and item["digests"]["sha256"] == module.SOURCE_SHA256
               and item["size"] == module.SOURCE_SIZE and not item["yanked"]]
    if len(matches) != 1:
        raise ValueError("source metadata differs from fixed identity")
    url = matches[0]["url"]
    if not url.startswith("https://files.pythonhosted.org/"):
        raise ValueError("unexpected source host")
    with urllib.request.urlopen(url, timeout=30) as response:
        raw = response.read(module.SOURCE_SIZE + 1)
    if len(raw) != module.SOURCE_SIZE or hashlib.sha256(raw).hexdigest() != module.SOURCE_SHA256:
        raise ValueError("source integrity mismatch")
    path = directory / module.SOURCE_NAME
    path.write_bytes(raw)
    return path


def patch_lock(raw, manifests):
    for module, prefix in ((hab, "habluetooth-7.2.2-"), (pyric, "pyric-0.1.6.3-")):
        data = manifests[module.SOURCE_NAME]
        digest = data["wheel_sha256"]
        if (data["source_sha256"] != module.SOURCE_SHA256 or not data["wheel"].startswith(prefix)
                or len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest)):
            raise ValueError("unexpected build identity")
        old = "--hash=sha256:" + module.SOURCE_SHA256
        if raw.count(old) != 1:
            raise ValueError("expected a unique source hash in candidate lock")
        raw = raw.replace(old, "--hash=sha256:" + digest)
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within 3.14 is required")
    locks = {}
    for name in DIRECT_INPUTS:
        raw = (ROOT / "requirements/candidates" / (name + ".txt")).read_text(encoding="utf-8")
        check_direct_pins(name, raw)
        locks[name] = raw
    output = args.output_dir.resolve()
    output.mkdir(exist_ok=False)
    sources = output / "sources"
    sources.mkdir()
    wheels = output / "wheels"
    wheels.mkdir()
    manifests = {}
    for module, script in ((hab, "build_habluetooth_wheel.py"), (pyric, "build_pyric_wheel.py")):
        path = fetch_source(module, sources)
        build = output / script.removesuffix(".py")
        subprocess.run([sys.executable, str(ROOT / "scripts" / script), str(path),
                        "--output-dir", str(build)], env=child_environment(), check=True, timeout=900)
        data = json.loads((build / "build-manifest.json").read_text())
        wheel = build / data["wheel"]
        if hashlib.sha256(wheel.read_bytes()).hexdigest() != data["wheel_sha256"]:
            raise ValueError("candidate wheel changed")
        shutil.copyfile(wheel, wheels / wheel.name)
        manifests[module.SOURCE_NAME] = data
    for name, raw in locks.items():
        (output / (name + ".txt")).write_text(patch_lock(raw, manifests), encoding="utf-8")
    (output / "wheel-manifests.json").write_text(json.dumps(manifests, indent=2) + "\n", encoding="utf-8")
    write_evidence(output)


if __name__ == "__main__":
    main()
