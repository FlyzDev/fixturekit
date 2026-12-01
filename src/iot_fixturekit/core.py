"""Explicit projection, not a general-purpose PII detector."""
import math
import re


class FixtureError(ValueError):
    """Input or policy violates the declared fixture contract."""


MAX_PROJECT_NODES = 200_000


_RULE_KEYS = {
    "object": {"type", "fields", "optional_fields"},
    "array": {"type", "items", "max_items"},
    "enum": {"type", "values"},
    "boolean": {"type"},
    "integer": {"type", "min", "max"},
    "number": {"type", "min", "max"},
}


def _validate_rule(rule):
    """Validate the entire declared tree, even branches with no input items."""
    pending = [(rule, 0)]
    visited = 0
    while pending:
        current, depth = pending.pop()
        visited += 1
        if depth > 64 or visited > 10000:
            raise FixtureError("policy complexity limit")
        if not isinstance(current, dict):
            raise FixtureError("invalid policy")
        kind = current.get("type")
        if not isinstance(kind, str) or kind not in _RULE_KEYS or set(current) - _RULE_KEYS[kind]:
            raise FixtureError("unsupported policy")
        if kind == "object":
            fields = current.get("fields")
            if not isinstance(fields, dict) or not all(isinstance(k, str) for k in fields):
                raise FixtureError("invalid object policy")
            optional = current.get("optional_fields", {})
            if not isinstance(optional, dict) or not all(isinstance(k, str) for k in optional):
                raise FixtureError("invalid optional object policy")
            if fields.keys() & optional.keys():
                raise FixtureError("overlapping object fields")
            if len(fields) + len(optional) + len(pending) + visited > 10000:
                raise FixtureError("policy complexity limit")
            pending.extend((child, depth + 1) for child in fields.values())
            pending.extend((child, depth + 1) for child in optional.values())
        elif kind == "array":
            limit = current.get("max_items", 1000)
            if type(limit) is not int or not 0 <= limit <= 10000 or "items" not in current:
                raise FixtureError("invalid array policy")
            pending.append((current["items"], depth + 1))
        elif kind == "enum":
            options = current.get("values")
            if not isinstance(options, list) or not options or not all(isinstance(v, str) for v in options):
                raise FixtureError("invalid enum policy")
        elif kind in ("integer", "number"):
            low, high = current.get("min"), current.get("max")
            if any(type(v) not in (int, float) or (type(v) is float and not math.isfinite(v))
                   for v in (low, high)) or low > high:
                raise FixtureError("numeric bounds required")


def project(value, rule):
    """Project JSON values using explicit object, list and scalar rules.

    Unknown object keys are omitted; selected optional fields are checked if present.
    Strings are never retained unless they
    match an explicit enum. Numeric values can still be sensitive; reviewers
    must assess the field semantics before selecting a policy.
    """
    _validate_rule(rule)
    return _project(value, rule, [MAX_PROJECT_NODES])


def _project(value, rule, remaining):
    # Count every emitted value, even when the same Python object appears
    # at multiple input positions. Do not return a partially projected tree.
    if remaining[0] <= 0:
        raise FixtureError("projection complexity limit")
    remaining[0] -= 1
    kind = rule["type"]
    if kind == "object":
        fields = rule.get("fields")
        if not isinstance(value, dict) or not isinstance(fields, dict):
            raise FixtureError("expected object")
        # Required fields must exist; optional fields are validated if present.
        # Unknown fields remain excluded, and no default or coercion is applied.
        if not all(isinstance(k, str) and k in value for k in fields):
            raise FixtureError("missing selected field")
        optional = rule.get("optional_fields", {})
        present = {k: child for k, child in optional.items() if k in value}
        if len(fields) + len(present) > remaining[0]:
            raise FixtureError("projection complexity limit")
        result = {k: _project(value[k], child, remaining) for k, child in fields.items()}
        result.update((k, _project(value[k], child, remaining)) for k, child in present.items())
        return result
    if kind == "array":
        limit = rule.get("max_items", 1000)
        if type(limit) is not int or not 0 <= limit <= 10000:
            raise FixtureError("invalid array limit")
        if not isinstance(value, list) or len(value) > limit or "items" not in rule:
            raise FixtureError("invalid array")
        if len(value) > remaining[0]:
            raise FixtureError("projection complexity limit")
        return [_project(item, rule["items"], remaining) for item in value]
    if kind == "enum":
        options = rule.get("values")
        if not isinstance(options, list) or not options or not all(
            isinstance(item, str) for item in options
        ):
            raise FixtureError("invalid enum policy")
        if not isinstance(value, str) or value not in options:
            raise FixtureError("unexpected enum value")
        return value
    if kind == "boolean":
        if type(value) is not bool:
            raise FixtureError("expected boolean")
        return value
    if kind == "integer":
        if type(value) is not int:
            raise FixtureError("expected integer")
    elif type(value) not in (float, int) or (
        type(value) is float and not math.isfinite(value)
    ):
        raise FixtureError("expected finite number")
    low, high = rule.get("min"), rule.get("max")
    if any(type(x) not in (int, float) or (type(x) is float and not math.isfinite(x))
           for x in (low, high)) or low > high:
        raise FixtureError("numeric bounds required")
    if not low <= value <= high:
        raise FixtureError("number outside policy bounds")
    return value


def build_fixture(value, policy, *, profile):
    """Build a versioned deterministic fixture envelope."""
    if not isinstance(profile, str) or not re.fullmatch(r"[a-z][a-z0-9_-]{0,63}", profile):
        raise FixtureError("invalid profile")
    return {"schema_version": 1, "profile": profile, "data": project(value, policy)}
