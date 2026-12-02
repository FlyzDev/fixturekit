"""Generate or check the deterministic public synthetic replay ZIP."""
import argparse
import hashlib
import io
from pathlib import Path
import tempfile
import zipfile

from run_published_switch_consumer import ROOT, export

DOWNLOAD = ROOT / "docs/downloads/fixturekit-switch-replay-a8.zip"
CHECKSUM = DOWNLOAD.with_suffix(".zip.sha256")
FILES = ("LICENSE", "README.md", "examples/tplink-replay/switch-trace.json",
         "examples/tplink-replay/test_switch_replay.py", "published.txt",
         "scripts/tplink_trace.py", "test-tools.txt")


def archive_bytes():
    with tempfile.TemporaryDirectory() as tmp:
        root = export(Path(tmp) / "export")
        if {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()} != set(FILES):
            raise ValueError("unexpected export files")
        output = io.BytesIO()
        with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_STORED) as archive:
            for name in FILES:
                info = zipfile.ZipInfo(name, (2026, 12, 2, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                archive.writestr(info, (root / name).read_bytes())
        return output.getvalue()


def checksum(raw):
    return (hashlib.sha256(raw).hexdigest() + "  " + DOWNLOAD.name + "\n").encode("ascii")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    raw = archive_bytes()
    if args.write:
        DOWNLOAD.parent.mkdir(parents=True, exist_ok=True)
        DOWNLOAD.write_bytes(raw)
        CHECKSUM.write_bytes(checksum(raw))
    elif DOWNLOAD.read_bytes() != raw or CHECKSUM.read_bytes() != checksum(raw):
        parser.exit(2, "Portable download does not match the fixed exporter.\n")
    print(checksum(raw).decode("ascii").strip())


if __name__ == "__main__":
    main()
