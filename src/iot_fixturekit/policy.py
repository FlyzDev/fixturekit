"""Strict, explicit fixture placeholder policy. Policies require human review."""
import re

_MAC = re.compile(r"(?:[0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}")
MAX_RULES = 128


def compile_policy(document):
    """Return exact (typed JSON path, rule, full value) triples.

    Version 1 only recognizes colon-delimited MAC placeholders. No wildcards,
    regex allowlists, credential exemptions, or global disable switches.
    """
    if not isinstance(document, dict) or set(document) != {"version", "placeholders"}:
        raise ValueError("invalid placeholder policy")
    if type(document["version"]) is not int or document["version"] != 1:
        raise ValueError("unsupported policy version")
    entries = document["placeholders"]
    if not isinstance(entries, list) or len(entries) > MAX_RULES:
        raise ValueError("invalid placeholder list")
    result = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != {"path", "rule", "value"}:
            raise ValueError("invalid placeholder entry")
        path, rule, value = entry["path"], entry["rule"], entry["value"]
        if not isinstance(path, list) or not 1 <= len(path) <= 32:
            raise ValueError("invalid placeholder path")
        if not all((type(p) is str and 0 < len(p) <= 256) or
                   (type(p) is int and 0 <= p <= 1000000) for p in path):
            raise ValueError("invalid path segment")
        if any(p in ("*", "**") for p in path):
            raise ValueError("wildcard not supported")
        if rule != "mac" or not isinstance(value, str) or not _MAC.fullmatch(value):
            raise ValueError("unsupported placeholder rule or value")
        item = (tuple(path), rule, value)
        if item in result:
            raise ValueError("duplicate placeholder")
        result.add(item)
    return frozenset(result)
