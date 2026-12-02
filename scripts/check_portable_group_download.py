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
    parser.add_argument("--version", choices=("a8", "a9"), default=None)
    args = parser.parse_args()
    if args.write and args.version is None:
        parser.error("--write requires an explicit version")
    for version in (args.version,) if args.version else ("a8", "a9"):
        download = DOWNLOAD.with_name(f"fixturekit-mixed-starter-{version}.zip")
        checksum_path = download.with_suffix(".zip.sha256")
        with tempfile.TemporaryDirectory() as directory:
            candidate = Path(directory) / "starter.zip"
            export(candidate, version)
            raw = candidate.read_bytes()
        checksum = (hashlib.sha256(raw).hexdigest() + "  " + download.name + "\n").encode("ascii")
        if args.write:
            download.write_bytes(raw)
            checksum_path.write_bytes(checksum)
        elif download.read_bytes() != raw or checksum_path.read_bytes() != checksum:
            parser.exit(2, "Portable mixed-profile download differs from exporter.\n")
        print(checksum.decode("ascii").strip())


if __name__ == "__main__":
    main()
