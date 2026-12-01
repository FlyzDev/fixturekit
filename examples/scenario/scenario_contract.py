"""Narrow, declarative synthetic climate scenario, not executable user code."""
from dataclasses import dataclass

from iot_fixturekit import build_fixture, FixtureError
from iot_fixturekit.audit import audit_json

KEYS = {"schema_version", "kind", "duration_s", "temperature_min",
        "temperature_max", "expected_statuses"}
STATUSES = ("available", "unavailable", "available")


@dataclass(frozen=True)
class Scenario:
    duration_s: int
    temperature_min: float
    temperature_max: float

    def snapshot(self, status, temperature=None):
        if status not in STATUSES:
            raise FixtureError("invalid climate status")
        if (status == "available") != (temperature is not None):
            raise FixtureError("temperature presence does not match status")
        fields = {"status": {"type": "enum", "values": ["available", "unavailable"]}}
        data = {"status": status}
        if status == "available":
            fields["temperature"] = {"type": "number", "min": self.temperature_min,
                                     "max": self.temperature_max}
            data["temperature"] = temperature
        fixture = build_fixture(data, {"type": "object", "fields": fields},
                                profile="virtual-climate")
        if audit_json(fixture):
            raise FixtureError("snapshot audit rejected")
        return fixture["data"]

    def verify_timeline(self, states):
        if type(states) is not list or len(states) != len(STATUSES):
            raise FixtureError("unexpected timeline length")
        for state, status in zip(states, STATUSES):
            expected_keys = {"status", "temperature"} if status == "available" else {"status"}
            if type(state) is not dict or set(state) != expected_keys or state["status"] != status:
                raise FixtureError("unexpected timeline state")
            self.snapshot(status, state.get("temperature"))


def load_scenario(value):
    if type(value) is not dict or set(value) != KEYS:
        raise FixtureError("invalid scenario fields")
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise FixtureError("unsupported scenario version")
    if value["kind"] != "climate-recovery" or value["expected_statuses"] != list(STATUSES):
        raise FixtureError("unsupported scenario kind or timeline")
    duration = value["duration_s"]
    if type(duration) is not int or not 1 <= duration <= 120:
        raise FixtureError("invalid duration")
    low, high = value["temperature_min"], value["temperature_max"]
    if any(type(n) not in (int, float) or not -50 <= n <= 100
           for n in (low, high)) or low > high:
        raise FixtureError("invalid temperature bounds")
    return Scenario(duration, low, high)
