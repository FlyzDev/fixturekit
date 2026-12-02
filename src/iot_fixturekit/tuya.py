"""Local Tuya diagnostics conversion; output requires human privacy review."""
import argparse
import copy
import json
import re
import sys
from pathlib import Path

from .audit import audit_json
from .cli import read_json
from .core import FixtureError

CATEGORY = re.compile(r"[a-z][a-z0-9]{0,31}")
PRODUCT = re.compile(r"[A-Za-z0-9]{1,64}")
FORBIDDEN = ("id", "terminal_id", "home_assistant")
MAX_CANDIDATE_BYTES = 8 * 1024 * 1024


class AuditRejected(FixtureError):
    """Candidate failed heuristic checks."""

    def __init__(self, findings):
        self.rules = tuple(sorted({finding.rule for finding in findings}))
        super().__init__("candidate rejected by fixture audit")


def _prepare_candidate(document):
    """Return (filename, candidate, serialized bytes), without mutating input.

    Implements the documented Tuya fixture extraction rules. Unknown datapoints
    are preserved for functional compatibility and may contain private data.
    A successful audit is not a privacy guarantee; review locally.
    """
    if not isinstance(document, dict) or not isinstance(document.get("data"), dict):
        raise FixtureError("expected diagnostics data object")
    # Drop excluded fields before copying or traversing their contents.
    # Audit the retained tree before making an independent API result.
    candidate = {key: value for key, value in document["data"].items()
                 if key not in FORBIDDEN}
    category = candidate.get("category")
    product = candidate.get("product_id")
    if not isinstance(category, str) or not CATEGORY.fullmatch(category):
        raise FixtureError("invalid category")
    if not isinstance(product, str) or not PRODUCT.fullmatch(product):
        raise FixtureError("invalid product id")
    if "status" in candidate:
        if not isinstance(candidate["status"], dict):
            raise FixtureError("invalid status object")
        if "device_info" in candidate["status"]:
            candidate["status"] = dict(candidate["status"])
            candidate["status"]["device_info"] = ""
    findings = audit_json(candidate, "tuya")
    if findings:
        raise AuditRejected(findings)
    return f"{category}_{product}.json", candidate, serialize_candidate(candidate)


def serialize_candidate(candidate):
    """Bound UTF-8 output, including the final newline, before creating a file."""
    encoder = json.JSONEncoder(indent=2, ensure_ascii=False, allow_nan=False)
    payload = bytearray()
    for chunk in encoder.iterencode(candidate):
        encoded = chunk.encode("utf-8")
        if len(payload) + len(encoded) + 1 > MAX_CANDIDATE_BYTES:
            raise FixtureError("candidate output exceeds size limit")
        payload.extend(encoded)
    if len(payload) + 1 > MAX_CANDIDATE_BYTES:
        raise FixtureError("candidate output exceeds size limit")
    payload.extend(b"\n")
    return payload


def convert_diagnostics(document):
    """Return a bounded, independent review candidate; do not mutate input."""
    filename, candidate, _ = _prepare_candidate(document)
    return filename, copy.deepcopy(candidate)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert Tuya diagnostics to a local review candidate")
    parser.add_argument("input")
    parser.add_argument("--output-dir", required=True, help="existing local review directory")
    args = parser.parse_args(argv)
    try:
        filename, _, payload = _prepare_candidate(read_json(args.input))
        target = Path(args.output_dir) / filename
        # Exclusive creation with restrictive permissions. Never replace existing files.
        import os
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(payload)
        except BaseException:
            target.unlink(missing_ok=True)
            raise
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
