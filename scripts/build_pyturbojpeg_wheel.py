"""Build the fixed PyTurboJPEG research candidate with locked build tools."""
import argparse
import hashlib
import json
import tempfile
import urllib.request
from pathlib import Path
import sys

from build_habluetooth_wheel import build_candidate, verify_archive

SOURCE_NAME = "pyturbojpeg-1.8.3.tar.gz"
SOURCE_SIZE = 12757
SOURCE_SHA256 = "c131591a3990cc57f45a8b2705d6261c25df913a19b1fe88de5e911dbe04a1d4"
SOURCE_DATE_EPOCH = 1704067200


def verify_source(path):
    return verify_archive(path, SOURCE_NAME, SOURCE_SIZE, SOURCE_SHA256)


def download_source(directory):
    with urllib.request.urlopen("https://pypi.org/pypi/pyturbojpeg/1.8.3/json", timeout=30) as response:
        metadata = json.load(response)
    matches = [item for item in metadata["urls"] if item["filename"] == SOURCE_NAME
               and item["size"] == SOURCE_SIZE and item["digests"]["sha256"] == SOURCE_SHA256
               and not item["yanked"]]
    if len(matches) != 1 or not matches[0]["url"].startswith("https://files.pythonhosted.org/"):
        raise ValueError("unexpected source identity")
    with urllib.request.urlopen(matches[0]["url"], timeout=30) as response:
        raw = response.read(SOURCE_SIZE + 1)
    if len(raw) != SOURCE_SIZE or hashlib.sha256(raw).hexdigest() != SOURCE_SHA256:
        raise ValueError("source integrity mismatch")
    path = Path(directory) / SOURCE_NAME
    path.write_bytes(raw)
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, nargs="?")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within 3.14 is required")
    if (args.source is None) == (not args.download):
        parser.error("choose exactly one local source or --download")
    with tempfile.TemporaryDirectory(prefix="fixturekit-jpeg-source-") as directory:
        source = download_source(directory) if args.download else args.source
        build_candidate(verify_source(source), args.output_dir, SOURCE_NAME,
                        SOURCE_SHA256, "pyturbojpeg-1.8.3-",
                        source_date_epoch=SOURCE_DATE_EPOCH)


if __name__ == "__main__":
    main()
