import argparse
import codecs
import json
import math
import re
import sys

from .core import FixtureError, build_fixture
from ._files import read_bounded_file

MAX_OUTPUT_BYTES = 8 * 1024 * 1024
# Raw JSON nesting includes policy wrapper objects; 64 rule levels can
# require 129 JSON containers. Keep a separate, wider parsing ceiling.
MAX_JSON_CONTAINERS = 160
MAX_JSON_SEPARATORS = 400_000
MAX_NUMBER_CHARS = 4300
_STRUCTURE = re.compile(r'["\\{}\[\],:]')


def _decode_json(raw):
    # Preserve the standard JSON decoder's UTF-8/16/32 detection,
    # including BOM-less UTF-16/32 and UTF-8 BOM.
    if raw.startswith((codecs.BOM_UTF32_BE, codecs.BOM_UTF32_LE)):
        encoding = "utf-32"
    elif raw.startswith((codecs.BOM_UTF16_BE, codecs.BOM_UTF16_LE)):
        encoding = "utf-16"
    elif raw.startswith(codecs.BOM_UTF8):
        encoding = "utf-8-sig"
    elif len(raw) >= 4 and raw[0] == raw[1] == 0:
        encoding = "utf-32-be"
    elif len(raw) >= 4 and raw[1] == raw[2] == raw[3] == 0:
        encoding = "utf-32-le"
    elif len(raw) >= 2 and raw[0] == 0:
        encoding = "utf-16-be"
    elif len(raw) >= 2 and raw[1] == 0:
        encoding = "utf-16-le"
    else:
        encoding = "utf-8"
    return raw.decode(encoding, errors="surrogatepass")


def _check_structure(text):
    """Bound structural work before json.loads allocates a parsed tree.

    This is not a JSON validator; the standard decoder checks syntax.
    Quotes, escaped characters and delimiters inside strings do not
    contribute to the nesting or separator budget.
    """
    in_string = False
    escaped_at = -1
    depth = separators = 0
    for match in _STRUCTURE.finditer(text):
        pos = match.start()
        char = match.group()
        if in_string:
            if pos == escaped_at:
                continue
            if char == "\\":
                escaped_at = pos + 1
            elif char == '"':
                in_string = False
        elif char == '"':
            in_string = True
        elif char in "{[":
            depth += 1
            if depth > MAX_JSON_CONTAINERS:
                raise FixtureError("JSON nesting limit")
        elif char in "}]":
            depth -= 1
            if depth < 0:
                raise FixtureError("invalid JSON structure")
        elif char in ",:":
            separators += 1
            if separators > MAX_JSON_SEPARATORS:
                raise FixtureError("JSON separator limit")


def _bounded_int(value):
    if len(value.lstrip("-")) > MAX_NUMBER_CHARS:
        raise FixtureError("JSON numeric token limit")
    return int(value)



def _reject_constant(_):
    raise FixtureError("non-finite JSON value")


def _finite_float(value):
    if len(value) > MAX_NUMBER_CHARS:
        raise FixtureError("JSON numeric token limit")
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
    try:
        raw = read_bounded_file(path, 8 * 1024 * 1024)
    except ValueError as exc:
        raise FixtureError(str(exc)) from None
    text = _decode_json(raw)
    _check_structure(text)
    return json.loads(text, parse_constant=_reject_constant, parse_float=_finite_float,
                      parse_int=_bounded_int, object_pairs_hook=_unique_object)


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
