"""FixtureKit interoperability pilot using a disposable HA test instance."""
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry
from freezegun.api import FrozenDateTimeFactory

from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json
from custom_components.hass_test_data_creator.const import DOMAIN
from custom_components.hass_test_data_creator.engine.signals import SignalSpec, value_at
from tests.conftest import create_devices, our_devices, state_of
from tests.faults.test_faults import advance

POLICY = {
    "type": "object",
    "fields": {"status": {"type": "enum", "values": ["available", "unavailable"]}},
    "optional_fields": {"temperature": {"type": "number", "min": -50, "max": 100}},
}


def snapshot(state):
    if state.state == "unavailable":
        data = {"status": "unavailable"}
    else:
        data = {"status": "available", "temperature": float(state.state)}
    result = build_fixture(data, POLICY, profile="virtual-climate")
    assert not audit_json(result)
    return result["data"]


def test_seeded_signal_projection():
    spec = SignalSpec(shape="sine", min=18, max=26, noise=0.02, seed=42)
    def series():
        return [
            build_fixture({"status": "available", "temperature": value_at(spec, t)},
                          POLICY, profile="virtual-climate")["data"]
            for t in range(0, 86400, 3600)
        ]
    first = series()
    assert first == series()
    assert len({item["temperature"] for item in first}) > 1
    assert all(18 <= item["temperature"] <= 26 for item in first)


async def test_virtual_climate_fault_recovery_and_cleanup(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
):
    await create_devices(hass, template="climate_sensor", count=1, name_pattern="Lab {nn}")
    assert len(our_devices(hass, entry)) == 1
    state = state_of(hass, "Lab 01", "temperature")
    assert state is not None
    entity_id = state.entity_id
    before = snapshot(state)
    assert before["status"] == "available"
    assert 18 <= before["temperature"] <= 26

    await hass.services.async_call(
        DOMAIN, "fire_event",
        {"device": "Lab 01", "entity": "temperature", "action": "fault_unavailable",
         "params": {"duration_s": 30}},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert snapshot(state_of(hass, "Lab 01", "temperature")) == {"status": "unavailable"}
    await advance(hass, freezer, 31)
    recovered = snapshot(state_of(hass, "Lab 01", "temperature"))
    assert recovered["status"] == "available"
    assert 18 <= recovered["temperature"] <= 26

    result = await hass.services.async_call(
        DOMAIN, "remove_all", {}, blocking=True, return_response=True
    )
    await hass.async_block_till_done()
    assert result["devices"] == 1
    assert not our_devices(hass, entry)
    assert not er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    assert hass.states.get(entity_id) is None
