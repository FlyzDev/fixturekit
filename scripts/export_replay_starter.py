"""Export or verify a fixed portable Alpha 9 synthetic replay starter."""
import argparse
import hashlib
from pathlib import Path
import stat
import tempfile
import zipfile

from export_group_consumer import ROOT, PINS

DEMO = ROOT / "examples/replay"
SOURCES = {"README.md": DEMO / "PORTABLE.md", "LICENSE": ROOT / "LICENSE",
           "replay_contract.py": DEMO / "replay_contract.py",
           "test_portable_replay.py": DEMO / "test_portable_replay.py"}
DOWNLOAD = ROOT / "docs/downloads/fixturekit-response-replay-a9.zip"


def export(path):
    members = {"requirements.txt": PINS["a9"].encode("ascii")}
    for name, source in SOURCES.items():
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > 256 * 1024:
            raise ValueError("invalid replay starter source")
        data = source.read_bytes()
        if len(data) > 256 * 1024:
            raise ValueError("replay starter member limit")
        members[name] = data
    with Path(path).open("xb") as handle, zipfile.ZipFile(handle, "w") as archive:
        for name, data in sorted(members.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "starter.zip"
        export(candidate)
        raw = candidate.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    checksum = (digest + "  " + DOWNLOAD.name + "\n").encode("ascii")
    checksum_path = DOWNLOAD.with_suffix(".zip.sha256")
    if args.write:
        DOWNLOAD.write_bytes(raw)
        checksum_path.write_bytes(checksum)
    elif DOWNLOAD.read_bytes() != raw or checksum_path.read_bytes() != checksum:
        parser.exit(2, "Portable response replay starter differs from exporter.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
