"""Adapt only selected tests of the pinned disposable upstream checkout."""
import argparse
import hashlib
from pathlib import Path
import subprocess

REVISION = "a1576e495be9c84446c1b5864ce95d893f897c9e"
FILES = {
    "tests/conftest.py": "a4a1167b022655ba9ce703d8d67ebf27dcbf01f34d74514a6fbb7c3ea042eca0",
    "tests/devices/test_lifecycle.py": "ba42cbae54dcb61ed0b7bb93fe7e4c1ec628a8004345626e68e29b2b7d800943",
    "tests/faults/test_faults.py": "34cfe3351edc937493be7da6afe688a2dfbd51666b9b59968adf02fc85526f95",
}
OLD = b"from pytest_homeassistant_custom_component."
NEW = b"from pytest_homeassistant."


def migrate(upstream):
    """Verify original bytes before replacing the documented import namespace."""
    upstream = Path(upstream)
    rev = subprocess.run(["git", "rev-parse", "HEAD"], cwd=upstream,
                         capture_output=True, text=True, timeout=10, check=True)
    if rev.stdout.strip() != REVISION:
        raise ValueError("unexpected upstream revision")
    pending = []
    for name, digest in FILES.items():
        path = upstream / name
        if not path.is_file() or path.is_symlink() or path.stat().st_size > 256 * 1024:
            raise ValueError("invalid upstream test file")
        raw = path.read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest or raw.count(OLD) != 1:
            raise ValueError("unexpected upstream test contents")
        pending.append((path, raw.replace(OLD, NEW)))
    for path, payload in pending:
        path.write_bytes(payload)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    args = parser.parse_args()
    migrate(args.upstream)
