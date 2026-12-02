"""Export or verify the deterministic Alpha 9 Tuya contributor starter."""
import argparse
import hashlib
from pathlib import Path
import stat
import tempfile
import zipfile

from export_group_consumer import ROOT, PINS

DEMO = ROOT / "examples/tuya-contributor"
SOURCES = {
    "README.md": DEMO / "PORTABLE.md",
    "LICENSE": ROOT / "LICENSE",
    "prepare_tuya.py": DEMO / "prepare_tuya.py",
    "test_prepare_tuya.py": DEMO / "test_prepare_tuya.py",
    "diagnostic.json": ROOT / "examples/pilot/tuya-loader-diagnostics.json",
    "diagnostic-rejected.json": DEMO / "diagnostic-rejected.json",
}
DOWNLOAD = ROOT / "docs/downloads/fixturekit-tuya-contributor-a9.zip"


def export(path):
    files = {"requirements.txt": PINS["a9"].encode("ascii")}
    for name, source in SOURCES.items():
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024:
            raise ValueError("invalid starter source")
        data = source.read_bytes()
        if len(data) > 256 * 1024:
            raise ValueError("starter member limit")
        files[name] = data
    with Path(path).open("xb") as handle, zipfile.ZipFile(handle, "w") as z:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        candidate = Path(tmp) / "starter.zip"
        export(candidate)
        raw = candidate.read_bytes()
    checksum = (hashlib.sha256(raw).hexdigest() + "  " + DOWNLOAD.name + "\n").encode("ascii")
    sidecar = DOWNLOAD.with_suffix(".zip.sha256")
    if args.write:
        DOWNLOAD.write_bytes(raw)
        sidecar.write_bytes(checksum)
    elif DOWNLOAD.read_bytes() != raw or sidecar.read_bytes() != checksum:
        parser.exit(2, "Portable Tuya starter differs from exporter.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
