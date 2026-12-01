"""Run a single synthetic scenario through three existing engines."""
import json
from pathlib import Path
from unittest.mock import patch

import aiohttp
import vcr
from deepdiff import DeepDiff
from homeassistant.helpers import entity_registry as er
from iot_fixturekit.cli import read_json
from custom_components.hass_test_data_creator.const import DOMAIN
from tests.conftest import create_devices, our_devices, state_of
from tests.faults.test_faults import advance
from .scenario_contract import load_scenario

URL = "https://device.example.invalid/api/state"


async def run_scenario(hass, entry, freezer, tmp_path, kind):
    scenario = load_scenario(read_json(Path(__file__).with_name(kind + ".json")))

    def observed():
        state = state_of(hass, "Lab 01", "temperature")
        assert state is not None
        if state.state == "unavailable":
            return scenario.snapshot("unavailable")
        return scenario.snapshot("available", float(state.state))

    if kind == "climate-frozen":
        await create_devices(
            hass, template="custom", count=1, name_pattern="Lab {nn}",
            entities=[{"key": "temperature", "platform": "sensor", "name": "Temperature",
                       "signal": {"shape": "saw", "min": scenario.temperature_min,
                                  "max": scenario.temperature_max,
                                  "period_s": 2 * (scenario.duration_s + 1), "decimals": 2}}],
        )
    else:
        await create_devices(hass, template="climate_sensor", count=1, name_pattern="Lab {nn}")
    assert len(our_devices(hass, entry)) == 1
    entity_id = state_of(hass, "Lab 01", "temperature").entity_id
    try:
        states = [observed()]
        await hass.services.async_call(
            DOMAIN, "fire_event",
            {"device": "Lab 01", "entity": "temperature",
             "action": "fault_frozen" if kind == "climate-frozen" else "fault_unavailable",
             "params": {"duration_s": scenario.duration_s}},
            blocking=True,
        )
        await hass.async_block_till_done()
        elapsed = scenario.duration_s // 2 if kind == "climate-frozen" else 0
        if elapsed:
            await advance(hass, freezer, elapsed)
        states.append(observed())
        await advance(hass, freezer, scenario.duration_s + 1 - elapsed)
        states.append(observed())
        scenario.verify_timeline(states)
    finally:
        result = await hass.services.async_call(
            DOMAIN, "remove_all", {}, blocking=True, return_response=True
        )
        await hass.async_block_till_done()
        assert result["devices"] == 1
        assert not our_devices(hass, entry)
        assert not er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
        assert hass.states.get(entity_id) is None

    cassette = tmp_path / "climate.json"
    interactions = [{
        "request": {"method": "GET", "uri": URL, "body": None, "headers": {}},
        "response": {
            "status": {"code": 200, "message": "OK"},
            "headers": {"Content-Type": ["application/json"]},
            "body": {"string": json.dumps(state, sort_keys=True)},
        },
    } for state in states]
    cassette.write_text(json.dumps({"version": 1, "interactions": interactions}))
    original = cassette.read_bytes()
    replayed = []
    with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")), \
         patch("socket.socket.connect", side_effect=AssertionError("Unexpected connect")), \
         vcr.use_cassette(str(cassette), serializer="json", record_mode="none") as tape:
        async with aiohttp.ClientSession() as session:
            for _ in states:
                async with session.get(URL) as response:
                    assert response.status == 200
                    replayed.append(await response.json())
        assert tape.play_count == 3
        assert tape.all_played
    assert cassette.read_bytes() == original
    scenario.verify_timeline(replayed)
    assert not DeepDiff(states, replayed, zip_ordered_iterables=True)
    changes = DeepDiff(states[0], states[1], threshold_to_diff_deeper=0)
    if kind == "climate-frozen":
        assert not changes
        recovered = DeepDiff(states[1], states[2], threshold_to_diff_deeper=0)
        assert set(recovered) == {"values_changed"}
        assert len(recovered["values_changed"]) == 1
    else:
        assert set(changes) == {"dictionary_item_removed", "values_changed"}
        assert len(changes["dictionary_item_removed"]) == 1
        assert len(changes["values_changed"]) == 1


async def test_shared_climate_recovery(hass, entry, freezer, tmp_path):
    await run_scenario(hass, entry, freezer, tmp_path, "climate-recovery")


async def test_shared_climate_frozen(hass, entry, freezer, tmp_path):
    await run_scenario(hass, entry, freezer, tmp_path, "climate-frozen")
