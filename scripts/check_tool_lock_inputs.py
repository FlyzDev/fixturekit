"""Reject drift between the fixed tool input pins and generated locks."""
import argparse
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1] / "requirements/locks"
NAMES = ("audit-tools", "release-build", "release-test")
PIN = r"([a-z0-9_-]+)==([^\s;\\]+)"


def check(source, lock):
    direct = [line.strip() for line in source.splitlines()
              if line.strip() and not line.lstrip().startswith("#")]
    locked = set(re.findall(r"^(" + PIN + r")\s+\\$", lock, re.M))
    matches = {value[0] for value in locked}
    if (not direct or len(set(direct)) != len(direct)
            or any(not re.fullmatch(PIN, pin) or pin not in matches for pin in direct)):
        raise ValueError("direct tool pins do not match unconditional lock entries")


def check_file(name):
    if name not in NAMES:
        raise ValueError("unknown tool environment")
    check((ROOT / (name + ".in")).read_text(encoding="utf-8"),
          (ROOT / (name + ".txt")).read_text(encoding="utf-8"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=NAMES, nargs="+")
    args = parser.parse_args()
    for name in args.name:
        check_file(name)
        print(name, "direct pins PASS")


if __name__ == "__main__":
    main()
