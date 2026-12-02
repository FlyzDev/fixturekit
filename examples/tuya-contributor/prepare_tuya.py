"""Experimental Tuya contributor helper, using published FixtureKit Alpha 9."""
import argparse
import json
import os
from pathlib import Path
import sys

from iot_fixturekit.cli import read_json
from iot_fixturekit.tuya import AuditRejected, convert_diagnostics, serialize_candidate

# Matches Tuya Device Handlers tests/test_fixtures.py at 72a24cb.
MEDIA_CODES = ("alarm_message", "alarm_msg", "doorbell_pic", "movement_detect_pic")


class MediaRejected(ValueError):
    """The existing upstream mask requirement was not met."""


def prepare(document):
    name, candidate = convert_diagnostics(document)
    status = candidate.get("status", {})
    if any(key in status and status[key] != "**REDACTED**" for key in MEDIA_CODES):
        raise MediaRejected("upstream mask required")
    return name, serialize_candidate(candidate)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("input", help="reviewed local synthetic diagnostic")
    parser.add_argument("--output-dir", required=True, type=Path,
                        help="existing local review directory")
    args = parser.parse_args(argv)
    try:
        name, payload = prepare(read_json(args.input))
        target = args.output_dir / name
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
    except MediaRejected:
        print('{"status":"rejected","rules":["tuya-upstream-media-mask"]}', file=sys.stderr)
        return 1
    except AuditRejected as exc:
        print(json.dumps({"status": "rejected", "rules": exc.rules}), file=sys.stderr)
        return 1
    except (OSError, ValueError, TypeError, RecursionError):
        print('{"status":"invalid-or-unwritable"}', file=sys.stderr)
        return 2
    print('{"status":"candidate-written","manual_review_required":true}')
    return 0


if __name__ == "__main__":
    sys.exit(main())

