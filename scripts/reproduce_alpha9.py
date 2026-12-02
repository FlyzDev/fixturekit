"""Read-only rehearsal of exact Alpha 9 source, in a trusted disposable checkout."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import zipfile
import zlib

from normalize_sdist import normalize

REVISION = "33f04e6a0abf74160ca6be573ce46a3d6f4d7ea9"
EPOCH = 1796231149
WHEEL = "iot_fixturekit-0.1.0a9-py3-none-any.whl"
SDIST = "iot_fixturekit-0.1.0a9.tar.gz"
WHEEL_SHA256 = "f07ea7f6a5cf6985ecb8216639d7ede2c4ba840f50bb7f464ac13e8afc642288"
SDIST_SHA256 = "124778e52b97cc28eb08735b3ad3a3375dd82961626afebf7330675d13578296"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def inventory(path):
    if path.suffix == ".whl":
        with zipfile.ZipFile(path) as archive:
            return {name: sha256(archive.read(name)) for name in archive.namelist()}
    with tarfile.open(path, "r:gz") as archive:
        return {member.name: sha256(archive.extractfile(member).read())
                for member in archive if member.isfile()}


def differences(actual, reference):
    a, b = inventory(actual), inventory(reference)
    return {"added": sorted(a.keys() - b.keys()),
            "removed": sorted(b.keys() - a.keys()),
            "changed": sorted(k for k in a.keys() & b.keys() if a[k] != b[k])}


def metadata_differences(actual, reference):
    if actual.suffix == ".whl":
        fields = ("create_system", "external_attr", "date_time", "compress_type")
        with zipfile.ZipFile(actual) as a, zipfile.ZipFile(reference) as b:
            x, y = {m.filename: m for m in a.infolist()}, {m.filename: m for m in b.infolist()}
    else:
        fields = ("mode", "uid", "gid", "uname", "gname", "mtime", "type", "size")
        with tarfile.open(actual) as a, tarfile.open(reference) as b:
            x, y = {m.name: m for m in a.getmembers()}, {m.name: m for m in b.getmembers()}
    return {field: sorted(k for k in x.keys() & y.keys()
                          if getattr(x[k], field) != getattr(y[k], field))
            for field in fields}


def reproduce(source, reference, output):
    source, reference, output = (Path(p).resolve() for p in (source, reference, output))
    if subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=source,
                               text=True).strip() != REVISION:
        raise ValueError("unexpected source revision")
    if subprocess.check_output(["git", "status", "--porcelain"], cwd=source,
                               text=True).strip():
        raise ValueError("source checkout not clean")
    for name, expected in ((WHEEL, WHEEL_SHA256), (SDIST, SDIST_SHA256)):
        if sha256((reference / name).read_bytes()) != expected:
            raise ValueError("published reference digest mismatch")
    output.mkdir()
    dist = output / "dist"
    env = dict(os.environ, SOURCE_DATE_EPOCH=str(EPOCH), PYTHONHASHSEED="0", TZ="UTC")
    subprocess.run([sys.executable, "-m", "build", "--no-isolation",
                    "--outdir", str(dist)], cwd=source, env=env, check=True)
    subprocess.run([sys.executable, "-m", "twine", "check", "--strict",
                    str(dist / WHEEL), str(dist / SDIST)], check=True)
    subprocess.run([sys.executable, str(source / "scripts/check_distribution.py"),
                    str(dist)], check=True)
    canonical = output / "canonical.tar.gz"
    canonical_reference = output / "reference-canonical.tar.gz"
    normalize(dist / SDIST, canonical, EPOCH, canonical_owner=True)
    normalize(reference / SDIST, canonical_reference, EPOCH, canonical_owner=True)
    result = {
        "revision": REVISION, "epoch": EPOCH,
        "platform": platform.system(), "machine": platform.machine(),
        "python": platform.python_version(), "zlib": zlib.ZLIB_RUNTIME_VERSION,
        "wheel_sha256": sha256((dist / WHEEL).read_bytes()),
        "canonical_sha256": sha256(canonical.read_bytes()),
        "canonical_reference_sha256": sha256(canonical_reference.read_bytes()),
        "wheel_member_differences": differences(dist / WHEEL, reference / WHEEL),
        "source_member_differences": differences(dist / SDIST, reference / SDIST),
        "wheel_metadata_differences": metadata_differences(dist / WHEEL, reference / WHEEL),
        "canonical_metadata_differences": metadata_differences(canonical, canonical_reference),
        "wheel_exact": (dist / WHEEL).read_bytes() == (reference / WHEEL).read_bytes(),
        "source_files_equal": inventory(dist / SDIST) == inventory(reference / SDIST),
        "canonical_equal_on_host": canonical.read_bytes() == canonical_reference.read_bytes(),
    }
    (output / "result.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    return all(result[k] for k in ("wheel_exact", "source_files_equal", "canonical_equal_on_host"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", required=True)
    parser.add_argument("--reference", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    return 0 if reproduce(args.source, args.reference, args.output) else 1


if __name__ == "__main__":
    sys.exit(main())
