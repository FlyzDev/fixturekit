"""Build the fixed PyTurboJPEG research candidate with locked build tools."""
import argparse
from pathlib import Path
import sys

from build_habluetooth_wheel import build_candidate, verify_archive

SOURCE_NAME = "pyturbojpeg-1.8.3.tar.gz"
SOURCE_SIZE = 12757
SOURCE_SHA256 = "c131591a3990cc57f45a8b2705d6261c25df913a19b1fe88de5e911dbe04a1d4"
SOURCE_DATE_EPOCH = 1704067200


def verify_source(path):
    return verify_archive(path, SOURCE_NAME, SOURCE_SIZE, SOURCE_SHA256)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        parser.error("Python 3.14.2+ within 3.14 is required")
    build_candidate(verify_source(args.source), args.output_dir, SOURCE_NAME,
                    SOURCE_SHA256, "pyturbojpeg-1.8.3-",
                    source_date_epoch=SOURCE_DATE_EPOCH)


if __name__ == "__main__":
    main()
