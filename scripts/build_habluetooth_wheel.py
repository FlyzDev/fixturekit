"""Experimental local build of one verified upstream source archive."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

if __package__:
    from .child_environment import child_environment
else:
    from child_environment import child_environment

ROOT = Path(__file__).resolve().parents[1]
SOURCE_NAME = "habluetooth-7.2.2.tar.gz"
SOURCE_SHA256 = "0ac541654962044c0d2ebb7a97c14675eb50db8a0c0cf9f8e253e9cd36bebb52"
SOURCE_SIZE = 132789


def verify_archive(path, name, size, digest):
    path = Path(path)
    if path.name != name or path.is_symlink() or not path.is_file():
        raise ValueError("expected the fixed regular source archive")
    with path.open("rb") as handle:
        raw = handle.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("source archive integrity mismatch")
    return raw


def verify_source(path):
    return verify_archive(path, SOURCE_NAME, SOURCE_SIZE, SOURCE_SHA256)


def build_candidate(raw, output, source_name, source_sha256, wheel_prefix, *, source_date_epoch=None):
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="fixturekit-wheel-build-") as temp:
        temp = Path(temp)
        source = temp / source_name
        source.write_bytes(raw)
        env = temp / "env"
        clean_env = child_environment()
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env)], env=clean_env, check=True, timeout=120)
        python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        subprocess.run(["uv", "pip", "sync", "--python", str(python),
                        "--require-hashes", "--only-binary", ":all:",
                        str(ROOT / "requirements/locks/habluetooth-build.txt")],
                       env=clean_env, check=True, timeout=360)
        build_env = clean_env.copy()
        if source_date_epoch is not None:
            build_env["SOURCE_DATE_EPOCH"] = str(source_date_epoch)
        subprocess.run(["uv", "build", "--wheel", "--offline", "--no-build-isolation",
                        "--python", str(python), "--out-dir", str(output), str(source)],
                       env=build_env, check=True, timeout=360)
    wheels = list(output.glob("*.whl"))
    if len(wheels) != 1 or not wheels[0].name.startswith(wheel_prefix):
        raise RuntimeError("expected exactly one candidate wheel")
    wheel = wheels[0]
    data = {"source_sha256": source_sha256, "wheel": wheel.name,
            "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
            "python": ".".join(map(str, sys.version_info[:3])),
            "platform": sys.platform, "status": "candidate"}
    if source_date_epoch is not None:
        data["source_date_epoch"] = source_date_epoch
    (output / "build-manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, sort_keys=True))
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within the 3.14 series is required")
    raw = verify_source(args.source)
    build_candidate(raw, args.output_dir, SOURCE_NAME, SOURCE_SHA256, "habluetooth-7.2.2-")


if __name__ == "__main__":
    main()
