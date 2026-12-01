"""Synthetic, source-informed consumer example; not an upstream fixture."""
import json
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1] / "examples" / "pilot"
FIXTURE = ROOT / "shelly-style-fixture.json"
POLICY = ROOT / "shelly-style-policy.json"


def test_consumer_accepts_documented_placeholder(iot_fixture_check):
    iot_fixture_check(FIXTURE, policy_path=POLICY)


def test_consumer_requires_explicit_policy(iot_fixture_check):
    with pytest.raises(pytest.fail.Exception, match="mac"):
        iot_fixture_check(FIXTURE)


def test_consumer_rejects_unapproved_field(iot_fixture_check, tmp_path):
    data = json.loads(FIXTURE.read_text())
    data["status"]["other"] = data["status"]["wifi"]["mac"]
    candidate = tmp_path / "device.json"
    candidate.write_text(json.dumps(data))
    with pytest.raises(pytest.fail.Exception, match="mac"):
        iot_fixture_check(candidate, policy_path=POLICY)


def test_consumer_does_not_modify_candidate(iot_fixture_check, tmp_path):
    candidate = tmp_path / "device.json"
    shutil.copyfile(FIXTURE, candidate)
    before = candidate.read_bytes()
    iot_fixture_check(candidate, policy_path=POLICY)
    assert candidate.read_bytes() == before
