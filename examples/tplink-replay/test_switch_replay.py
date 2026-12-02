"""Use the published FixtureKit pytest hook to guard a recorded consumer trace."""
import json
from pathlib import Path
import sys

import pytest

TRACE = Path(__file__).with_name("switch-trace.json")
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from tplink_trace import load, validate


def consumer_state(fixture, available):
    """Example application logic; cached relay data cannot indicate availability."""
    if not available:
        return "unavailable"
    return "on" if fixture["data"]["relay_state"] == 1 else "off"


@pytest.fixture
def observations(iot_fixture_check):
    # Audit before loading or using the explicitly synthetic sample.
    iot_fixture_check(TRACE)
    return validate(json.loads(load(TRACE)))


@pytest.mark.parametrize("index", range(7))
def test_recorded_switch_state(observations, index):
    item = observations[index]
    assert consumer_state(item["fixture"], item["available"]) == item["state"]


def test_cached_on_is_not_available():
    # Additional synthetic counterexample: a cached ON value is not fresh either.
    assert consumer_state({"data": {"relay_state": 1}}, False) == "unavailable"


def test_trace_rejects_stale_as_fresh(observations):
    observations[3]["available"] = True
    with pytest.raises(ValueError, match="observation"):
        validate({"schema_version": 1, "observations": observations})
