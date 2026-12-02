"""Generate or verify the public mixed-profile starter and checksum."""
import argparse
import hashlib
from pathlib import Path
import tempfile

from export_group_consumer import ROOT, export

DOWNLOAD = ROOT / "docs/downloads/fixturekit-mixed-starter-a8.zip"
CHECKSUM = DOWNLOAD.with_suffix(".zip.sha256")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        candidate = Path(directory) / "starter.zip"
        export(candidate)
        raw = candidate.read_bytes()
    checksum = (hashlib.sha256(raw).hexdigest() + "  " + DOWNLOAD.name + "\n").encode("ascii")
    if args.write:
        DOWNLOAD.write_bytes(raw)
        CHECKSUM.write_bytes(checksum)
    elif DOWNLOAD.read_bytes() != raw or CHECKSUM.read_bytes() != checksum:
        parser.exit(2, "Portable mixed-profile download differs from exporter.\n")
    print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
