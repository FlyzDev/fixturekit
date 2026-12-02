"""Experimental local build of one verified upstream source archive."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE_NAME = "habluetooth-7.2.2.tar.gz"
SOURCE_SHA256 = "0ac541654962044c0d2ebb7a97c14675eb50db8a0c0cf9f8e253e9cd36bebb52"
SOURCE_SIZE = 132789


def verify_source(path):
    path = Path(path)
    if path.name != SOURCE_NAME or path.is_symlink() or not path.is_file():
        raise ValueError("expected the fixed regular source archive")
    with path.open("rb") as handle:
        raw = handle.read(SOURCE_SIZE + 1)
    if len(raw) != SOURCE_SIZE or hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("source archive integrity mismatch")
    return raw


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within the 3.14 series is required")
    raw = verify_source(args.source)
    output = args.output_dir.resolve()
    output.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="fixturekit-wheel-build-") as temp:
        temp = Path(temp)
        source = temp / SOURCE_NAME
        source.write_bytes(raw)
        env = temp / "env"
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env)], check=True, timeout=120)
        python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        subprocess.run(["uv", "pip", "sync", "--python", str(python),
                        "--require-hashes", "--only-binary", ":all:",
                        str(ROOT / "requirements/locks/habluetooth-build.txt")],
                       check=True, timeout=360)
        subprocess.run(["uv", "build", "--wheel", "--offline", "--no-build-isolation",
                        "--python", str(python), "--out-dir", str(output), str(source)],
                       check=True, timeout=360)
    wheels = list(output.glob("habluetooth-7.2.2-*.whl"))
    if len(wheels) != 1:
        raise RuntimeError("expected exactly one candidate wheel")
    wheel = wheels[0]
    data = {"source_sha256": SOURCE_SHA256, "wheel": wheel.name,
            "wheel_sha256": hashlib.sha256(wheel.read_bytes()).hexdigest(),
            "python": ".".join(map(str, sys.version_info[:3])),
            "platform": sys.platform, "status": "candidate"}
    (output / "build-manifest.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
