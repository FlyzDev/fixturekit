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


class AuditRejected(FixtureError):
    """Candidate failed heuristic checks."""

    def __init__(self, findings):
        self.rules = tuple(sorted({finding.rule for finding in findings}))
        super().__init__("candidate rejected by fixture audit")


def convert_diagnostics(document):
    """Return (filename, candidate), without mutating input.

    Implements the documented Tuya fixture extraction rules. Unknown datapoints
    are preserved for functional compatibility and may contain private data.
    A successful audit is not a privacy guarantee; review locally.
    """
    if not isinstance(document, dict) or not isinstance(document.get("data"), dict):
        raise FixtureError("expected diagnostics data object")
    candidate = copy.deepcopy(document["data"])
    for key in FORBIDDEN:
        candidate.pop(key, None)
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
            candidate["status"]["device_info"] = ""
    findings = audit_json(candidate, "tuya")
    if findings:
        raise AuditRejected(findings)
    # Catch non-JSON and non-finite values before exposing the candidate.
    json.dumps(candidate, allow_nan=False)
    return f"{category}_{product}.json", candidate


def main(argv=None):
    parser = argparse.ArgumentParser(description="Convert Tuya diagnostics to a local review candidate")
    parser.add_argument("input")
    parser.add_argument("--output-dir", required=True, help="existing local review directory")
    args = parser.parse_args(argv)
    try:
        filename, candidate = convert_diagnostics(read_json(args.input))
        payload = (json.dumps(candidate, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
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
