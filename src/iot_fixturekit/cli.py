import argparse
import json
import math
import sys
from pathlib import Path

from .core import FixtureError, build_fixture

MAX_OUTPUT_BYTES = 8 * 1024 * 1024


def _reject_constant(_):
    raise FixtureError("non-finite JSON value")


def _finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise FixtureError("non-finite JSON value")
    return result


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise FixtureError("duplicate JSON key")
        result[key] = value
    return result


def read_json(path):
    with Path(path).open("rb") as handle:
        raw = handle.read(8 * 1024 * 1024 + 1)
    if len(raw) > 8 * 1024 * 1024:
        raise FixtureError("input exceeds size limit")
    return json.loads(raw, parse_constant=_reject_constant, parse_float=_finite_float,
                      object_pairs_hook=_unique_object)


def serialize_fixture(fixture):
    """Bound ASCII JSON output (including its logical final newline) before writing."""
    encoder = json.JSONEncoder(sort_keys=True, indent=2, allow_nan=False,
                               ensure_ascii=True)
    chunks = []
    remaining = MAX_OUTPUT_BYTES - 1
    for chunk in encoder.iterencode(fixture):
        # With ensure_ascii=True each character occupies exactly one byte.
        remaining -= len(chunk)
        if remaining < 0:
            raise FixtureError("serialized fixture exceeds size limit")
        chunks.append(chunk)
    return "".join(chunks)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Project diagnostic JSON into a fixture")
    parser.add_argument("input")
    parser.add_argument("--policy", required=True)
    parser.add_argument("--profile", required=True)
    args = parser.parse_args(argv)
    try:
        fixture = build_fixture(read_json(args.input), read_json(args.policy), profile=args.profile)
        output = serialize_fixture(fixture)
    except (OSError, ValueError, RecursionError, TypeError):
        # Do not expose raw values, file paths, or malformed policy details.
        print("fixture rejected; inspect input and policy locally", file=sys.stderr)
        return 2
    print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
