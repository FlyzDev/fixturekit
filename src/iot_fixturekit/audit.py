"""Conservative fixture linting. Findings never contain matched values."""
import argparse
import json
import math
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from .cli import read_json
from ._files import read_bounded_file
from .policy import compile_policy
from .plugwise import has_unmasked_field

LIMIT = 8 * 1024 * 1024
MAX_DEPTH = 64
MAX_NODES = 200_000
MAX_TEXT_CHARS = LIMIT
MAX_JSON_TEXT_CHARS = LIMIT
MAX_FINDINGS = 4096
PATTERNS = {
    "email": re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
    "mac": re.compile(r"(?<![0-9A-Fa-f])(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}(?![0-9A-Fa-f])"),
    "jwt": re.compile(r"(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{16,}(?![A-Za-z0-9_-])"),
    "private-key": re.compile(r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
    # Bounded user:password authority in common network and IoT URIs.
    # Deliberately no username-only, query-string or arbitrary scheme detection.
    "uri-credentials": re.compile(
        r"(?<![A-Za-z0-9+.-])(?:https?|rtsps?|mqtts?|tapo|ftps?|sftp)://"
        r"""[^\s/:@?#<>"']{1,256}:[^\s/@?#<>"']{1,4096}@[^\s/@?#<>"']""",
        re.I,
    ),
}
SAFE_EMAIL = re.compile(r"[^@]+@(?:[A-Za-z0-9-]+\.)*example\.invalid$", re.I)
SENSITIVE = frozenset({
    "password", "passwd", "accesstoken", "refreshtoken", "clienttoken", "authtoken",
    "authorization", "cookie", "setcookie", "privatekey", "apikey", "token",
})
PLACEHOLDERS = ("", "<redacted>", "**REDACTED**", "__REDACTED__")
PROFILES = ("generic", "tuya", "overkiz", "kasa", "pyisyox", "plugwise")
# Opt-in check for the zero-masked pairing fields used by python-kasa
# SMART and legacy IOT redactors. Not an exhaustive fixture schema.
KASA_PAIRING_FIELDS = frozenset({
    "setup_code", "setup_payload", "mfi_setup_code", "mfi_setup_id",
    "mfi_token_token", "mfi_token_uuid",
})
KASA_ZERO_MASK = re.compile(r"[0 :;,/()+.=-]+")
# Deliberately narrow initial profile: these exact state names were observed
# in the upstream masking convention. This is not an exhaustive schema.
OVERKIZ_SENSITIVE_STATES = frozenset({
    "core:SerialNumber", "core:DeviceSerialNumberState",
    "core:NetworkMacState", "core:MacAddress",
    "core:SSIDState", "core:NameState",
    "homekit:SetupCode", "homekit:SetupPayload",
    "core:LocalIPv4AddressState", "core:IPAddress",
    "core:IPAddressState",
})
# Upstream string obfuscation preserves punctuation and replaces word runs.
# Allow only a restricted set of separators surrounding actual mask markers.
OVERKIZ_MASK = re.compile(r"[ *:;,/()]+")


@dataclass(frozen=True)
class Finding:
    rule: str
    line: int


def _safe_match(rule, value):
    if rule == "email":
        return SAFE_EMAIL.fullmatch(value) is not None
    if rule == "mac":
        return value == "00:00:00:00:00:00"
    return False


# Each literal is necessary (not sufficient) for its corresponding regex.
# Keep this mapping in sync with PATTERNS; unknown rules use the full scan.
_REQUIRED_MARKERS = {"email": "@", "mac": ":", "jwt": "eyJ",
                     "private-key": "-----BEGIN ", "uri-credentials": "://"}
_LINE_BREAK = re.compile(r"\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]")


def _lines(text):
    """Yield the same nonempty lines and ordinals as str.splitlines()."""
    start = number = 0
    for number, match in enumerate(_LINE_BREAK.finditer(text), 1):
        if match.start() > start:
            yield number, text[start:match.start()]
        start = match.end()
    if start < len(text):
        yield number + 1, text[start:]


def audit_text(text):
    """Return rule IDs and line numbers, never source fragments."""
    if not isinstance(text, str) or len(text) > MAX_TEXT_CHARS:
        raise ValueError("text audit size limit")
    active = [(rule, pattern, _REQUIRED_MARKERS.get(rule))
              for rule, pattern in PATTERNS.items()
              if rule not in _REQUIRED_MARKERS or _REQUIRED_MARKERS[rule] in text]
    if not active:
        return []
    results = set()
    for line, value in _lines(text):
        for rule, pattern, marker in active:
            if marker is not None and marker not in value:
                continue
            if any(not _safe_match(rule, m.group()) for m in pattern.finditer(value)):
                results.add(Finding(rule, line))
                if len(results) > MAX_FINDINGS:
                    raise ValueError("text audit finding limit")
    return sorted(results, key=lambda f: (f.line, f.rule))


def _key(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())


def audit_json(data, profile="generic", *, policy=None):
    """Check parsed values, including escaped JSON strings.

    Line 0 denotes a structural finding, not a precise source location.
    This is a heuristic, not a privacy guarantee.
    """
    if profile not in PROFILES or profile == "plugwise":
        raise ValueError("unknown profile")
    findings = set()
    exceptions = compile_policy(policy) if policy is not None else frozenset()
    pending = 1
    visited = 0
    remaining_text = MAX_JSON_TEXT_CHARS

    def charge_text(value):
        nonlocal remaining_text
        if len(value) > MAX_TEXT_CHARS or len(value) > remaining_text:
            raise ValueError("JSON audit text budget exceeded")
        remaining_text -= len(value)
        # Validate before profile-specific processing or lexical checks.
        value.encode("utf-8")

    def reserve(count):
        nonlocal pending
        if count > MAX_NODES - visited - pending:
            raise ValueError("JSON audit complexity limit")
        pending += count

    def walk(path, node, is_key=False):
        # Reserve siblings without allocating a path tuple for each one.
        # Recursion is bounded by MAX_DEPTH; shared references are counted
        # per occurrence, and cycles fail at the depth limit.
        nonlocal pending, visited
        pending -= 1
        visited += 1
        if visited > MAX_NODES or len(path) > MAX_DEPTH:
            raise ValueError("JSON audit complexity limit")
        if isinstance(node, dict):
            reserve(2 * len(node))
            for key, value in node.items():
                if not isinstance(key, str):
                    raise ValueError("non-string JSON object key")
                charge_text(key)
                if isinstance(value, str):
                    charge_text(value)
            if profile == "overkiz":
                state = node.get("name")
                if isinstance(state, str) and state in OVERKIZ_SENSITIVE_STATES:
                    value = node.get("value")
                    masked = isinstance(value, str) and (
                        value in PLACEHOLDERS
                        or ("*" in value and OVERKIZ_MASK.fullmatch(value) is not None)
                    )
                    if value is not None and not masked:
                        findings.add(Finding("overkiz-unmasked-state", 0))
            for key, value in node.items():
                # PyISYox treats the entire ssl response field as sensitive.
                # Check its masking convention without inspecting its contents.
                if profile == "pyisyox" and key == "ssl":
                    if value is not None and value not in PLACEHOLDERS:
                        findings.add(Finding("pyisyox-unmasked-ssl", 0))
                if profile == "kasa" and key in KASA_PAIRING_FIELDS:
                    masked = isinstance(value, str) and (
                        value in PLACEHOLDERS
                        or ("0" in value and KASA_ZERO_MASK.fullmatch(value) is not None)
                    )
                    if value is not None and not masked:
                        findings.add(Finding("kasa-unmasked-pairing", 0))
                if _key(key) in SENSITIVE and value is not None and value not in PLACEHOLDERS:
                    findings.add(Finding("sensitive-field", 0))
            # Match the former LIFO traversal order, including value
            # before key and the original local preflight of all siblings.
            for key, value in reversed(node.items()):
                child_path = path + (key,)
                walk(child_path, value)
                walk(child_path, key, True)
        elif isinstance(node, list):
            reserve(len(node))
            for item in node:
                if isinstance(item, str):
                    charge_text(item)
            for index in range(len(node) - 1, -1, -1):
                walk(path + (index,), node[index])
        elif isinstance(node, str):
            findings.update(
                Finding(f.rule, 0) for f in audit_text(node)
                if is_key or (path, f.rule, node) not in exceptions
            )
        elif type(node) is float and not math.isfinite(node):
            raise ValueError("non-finite JSON value")
        elif node is not None and type(node) not in (bool, int, float):
            raise ValueError("unsupported JSON value")
    if isinstance(data, str):
        charge_text(data)
    walk((), data)
    if profile == "tuya":
        if not isinstance(data, dict):
            findings.add(Finding("tuya-shape", 0))
        else:
            if any(k in data for k in ("id", "terminal_id", "home_assistant")):
                findings.add(Finding("tuya-forbidden-root", 0))
            if not all(isinstance(data.get(k), str) and data[k] for k in ("category", "product_id")):
                findings.add(Finding("tuya-shape", 0))
            status = data.get("status", {})
            if not isinstance(status, dict):
                findings.add(Finding("tuya-status-shape", 0))
            elif status.get("device_info") not in (None, ""):
                findings.add(Finding("tuya-device-info", 0))
    return sorted(findings, key=lambda f: f.rule)


# HAR stores headers and cookies as name/value records, not JSON keys.
_HAR_SENSITIVE_HEADERS = frozenset({
    "authorization", "proxy-authorization", "cookie", "set-cookie", "x-api-key",
})


def _har_findings(data):
    """Check recognized HAR request/response records after the bounded JSON audit.

    This is not full HAR schema validation. Unrecognized shapes, bodies and
    query strings remain outside these structural checks.
    """
    findings = set()
    # Preserve ordinary JSON auditing for files without a HAR entries path.
    log = data.get("log") if isinstance(data, dict) else None
    if not isinstance(log, dict) or "entries" not in log:
        return findings
    entries = log["entries"]
    if not isinstance(entries, list):
        raise ValueError("invalid HAR entries")

    def masked(value):
        return isinstance(value, str) and value in PLACEHOLDERS

    for entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("invalid HAR entry")
        for side in ("request", "response"):
            if side not in entry:
                continue
            message = entry[side]
            if not isinstance(message, dict):
                raise ValueError("invalid HAR message")
            for field in ("headers", "cookies"):
                if field not in message:
                    continue
                records = message[field]
                if not isinstance(records, list):
                    raise ValueError("invalid HAR record list")
                for record in records:
                    if not isinstance(record, dict):
                        raise ValueError("invalid HAR record")
                    name = record.get("name")
                    if not isinstance(name, str) or not name:
                        raise ValueError("invalid HAR record name")
                    if field == "headers":
                        if name.lower() in _HAR_SENSITIVE_HEADERS:
                            if not masked(record.get("value")):
                                findings.add(Finding("har-sensitive-header", 0))
                        elif not isinstance(record.get("value"), str):
                            raise ValueError("invalid HAR header value")
                    elif not masked(record.get("value")):
                        findings.add(Finding("har-unmasked-cookie", 0))
    return findings


def audit_file(path, profile="generic", *, policy=None):
    """Audit a bounded local file with the same rules for CLI and integrations."""
    path = Path(path)
    if profile == "plugwise":
        if path.suffix.lower() != ".xml" or policy is not None:
            raise ValueError("plugwise requires XML without JSON policy")
        raw = read_bounded_file(path, LIMIT)
        text = raw.decode("utf-8")
        # Validate XML before running generic checks.
        unmasked = has_unmasked_field(text)
        findings = set(audit_text(text))
        if unmasked:
            findings.add(Finding("plugwise-unmasked-field", 0))
        return sorted(findings, key=lambda f: (f.line, f.rule))
    if path.suffix.lower() in (".json", ".har"):
        data = read_json(path)
        findings = audit_json(data, profile, policy=policy)
        if path.suffix.lower() == ".har":
            return sorted(set(findings) | _har_findings(data), key=lambda f: f.rule)
        return findings
    if profile != "generic" or policy is not None:
        raise ValueError("profile or policy requires JSON")
    raw = read_bounded_file(path, LIMIT)
    return audit_text(raw.decode("utf-8"))


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local fixture lint; no matched values in output")
    parser.add_argument("files", nargs="+")
    parser.add_argument("--profile", choices=PROFILES, default="generic")
    parser.add_argument("--policy", help="explicit JSON placeholder policy")
    args = parser.parse_args(argv)
    try:
        policy = read_json(args.policy) if args.policy is not None else None
        if args.policy is not None:
            compile_policy(policy)
    except (OSError, ValueError, TypeError, RecursionError):
        print('{"error":"invalid-placeholder-policy"}')
        return 2
    result = 0
    for index, name in enumerate(args.files, 1):
        try:
            findings = audit_file(name, args.profile, policy=policy)
            print(json.dumps({"file_index": index, "findings": [
                {"rule": f.rule, "line": f.line} for f in findings
            ]}, sort_keys=True))
            if findings:
                result = max(result, 1)
        except (OSError, ValueError, TypeError, RecursionError):
            print(json.dumps({"file_index": index, "error": "unreadable-or-invalid"}))
            result = 2
    return result


if __name__ == "__main__":
    sys.exit(main())
