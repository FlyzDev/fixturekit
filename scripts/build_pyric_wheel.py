"""Experimental local wheel build for the fixed PyRIC source archive."""
import argparse
from pathlib import Path
import sys

from build_habluetooth_wheel import build_candidate, verify_archive

SOURCE_NAME = "PyRIC-0.1.6.3.tar.gz"
SOURCE_SIZE = 870401
SOURCE_DATE_EPOCH = 1704067200
SOURCE_SHA256 = "b539b01cafebd2406c00097f94525ea0f8ecd1dd92f7731f43eac0ef16c2ccc9"


def verify_source(path):
    return verify_archive(path, SOURCE_NAME, SOURCE_SIZE, SOURCE_SHA256)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within the 3.14 series is required")
    build_candidate(verify_source(args.source), args.output_dir, SOURCE_NAME,
                    SOURCE_SHA256, "pyric-0.1.6.3-", source_date_epoch=SOURCE_DATE_EPOCH)


if __name__ == "__main__":
    main()
