"""Optional python-kasa measurement observation helpers for synthetic tests."""
from copy import deepcopy
import math
from kasa.emeterstatus import EmeterStatus
from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json

LEGACY = {"power": 12.5, "voltage": 230.0, "current": 0.054, "total": 1.25}
SCALED = {"power_mw": 12500, "voltage_mv": 230000, "current_ma": 54, "total_wh": 1250}
BOUNDS = {"power": (0, 100000), "voltage": (0, 1000), "current": (0, 1000), "total": (0, 1000000)}
FIELDS = tuple(BOUNDS)


def read_measurements(payload):
    """Classify actual getter outcomes, not connection/device safety."""
    meter = EmeterStatus(deepcopy(payload))
    try:
        values = {name: getattr(meter, name) for name in FIELDS}
    except (TypeError, ValueError, KeyError, OverflowError):
        return "error", None
    if any(value is not None and (type(value) not in (int, float) or not math.isfinite(value))
           for value in values.values()):
        return "invalid", None
    return "normalized", values


def project(values):
    policy = {"type": "object", "fields": {
        name: {"type": "number", "min": low, "max": high}
        for name, (low, high) in BOUNDS.items()
    }}
    fixture = build_fixture(values, policy, profile="kasa")
    if audit_json(fixture, profile="kasa"):
        raise RuntimeError("unexpected audit finding")
    return fixture["data"]
