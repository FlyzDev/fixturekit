"""Retain counts-only research evidence, not raw pytest XML or tracebacks."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def summarize(path, code):
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    valid = False
    try:
        with path.open("rb") as handle:
            raw = handle.read(256 * 1024 + 1)
        if len(raw) > 256 * 1024:
            raise ValueError("oversized report")
        root = ET.fromstring(raw)
        suites = [root] if root.tag == "testsuite" else list(root)
        if not suites or any(s.tag != "testsuite" for s in suites):
            raise ValueError("unexpected XML")
        for key in counts:
            counts[key] = sum(int(s.attrib[key]) for s in suites)
        valid = all(n >= 0 for n in counts.values())
    except (OSError, ValueError, KeyError, ET.ParseError):
        pass
    passed = valid and code == 0 and counts == {"tests": 1, "failures": 0, "errors": 0, "skipped": 0}
    return {"schema_version": 1, "scope": "research-only-tplink-switch",
            "status": "pass" if passed else "error", "exit_code": code,
            "valid_counts": valid, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--junit", type=Path, required=True)
    parser.add_argument("--exit-code", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.junit, args.exit_code)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2)
        handle.write("\n")
    print(json.dumps(result))
    return 0 if result["status"] == "pass" else 2


if __name__ == "__main__":
    raise SystemExit(main())
