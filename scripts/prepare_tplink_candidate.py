"""Prepare a separate pre-release TP-Link scratch lock from fixed local builds.

Use a fresh verified HA probe output for the first two wheels and a
verified PyTurboJPEG build. This does not install, download or execute
the pilot. No change to the default HA candidate catalog.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil

import build_habluetooth_wheel as hab
import build_pyric_wheel as pyric
import build_pyturbojpeg_wheel as jpeg
from probe_ha_wheels import patch_lock

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "examples/tplink-lifecycle/requirements-beta.txt"


def prepare(base, jpeg_build, output, *, stable=False):
    base, jpeg_build, output = map(Path, (base, jpeg_build, output))
    manifests = json.loads((base / "wheel-manifests.json").read_text())
    j = json.loads((jpeg_build / "build-manifest.json").read_text())
    if set(manifests) != {hab.SOURCE_NAME, pyric.SOURCE_NAME}:
        raise ValueError("unexpected HA source manifest")
    manifests[jpeg.SOURCE_NAME] = j
    lock_source = LOCK.with_name("requirements-stable.txt") if stable else LOCK
    raw = lock_source.read_text()
    original_digest = hashlib.sha256(lock_source.read_bytes()).hexdigest()
    patched = patch_lock(raw, manifests)
    if (j["source_sha256"] != jpeg.SOURCE_SHA256
            or j["wheel"] != "pyturbojpeg-1.8.3-py3-none-any.whl"):
        raise ValueError("unexpected PyTurboJPEG identity")
    old = "--hash=sha256:" + jpeg.SOURCE_SHA256
    if patched.count(old) != 1:
        raise ValueError("expected one JPEG source digest")
    patched = patched.replace(old, "--hash=sha256:" + j["wheel_sha256"])
    wheels = []
    for module in (hab, pyric, jpeg):
        data = manifests[module.SOURCE_NAME]
        name = data["wheel"]
        if Path(name).name != name or not name.endswith(".whl"):
            raise ValueError("invalid wheel filename")
        path = (jpeg_build if module is jpeg else base / "wheels") / name
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected regular wheel")
        if hashlib.sha256(path.read_bytes()).hexdigest() != data["wheel_sha256"]:
            raise ValueError("wheel digest mismatch")
        wheels.append(path)
    output.mkdir(exist_ok=False)
    (output / "wheels").mkdir()
    for wheel in wheels:
        shutil.copyfile(wheel, output / "wheels" / wheel.name)
    lock = output / "tplink.txt"
    lock.write_text(patched, encoding="utf-8")
    evidence = {"status": "research-only-observed-not-attested",
                "original_lock_sha256": original_digest,
                "scratch_lock_sha256": hashlib.sha256(lock.read_bytes()).hexdigest(),
                "wheels": manifests}
    (output / "build-evidence.json").write_text(json.dumps(evidence, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ha-probe", required=True, type=Path)
    parser.add_argument("--jpeg-build", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--stable", action="store_true")
    args = parser.parse_args()
    prepare(args.ha_probe, args.jpeg_build, args.output_dir, stable=args.stable)


if __name__ == "__main__":
    main()
