import asyncio
import json
import os
from pathlib import Path
import socketserver
import struct
import threading
from unittest.mock import AsyncMock, patch
from importlib.metadata import version
import pytest
import pytest_socket
from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json
from kasa.transports.xortransport import XorEncryption
from homeassistant.components import tplink
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import Platform
from homeassistant.core import callback
from homeassistant.helpers import entity_registry
from pytest_homeassistant.common import MockConfigEntry

RELAY_POLICY = {
    "type": "object",
    "fields": {"relay_state": {"type": "integer", "min": 0, "max": 1}},
}


def assert_projected_relay(coordinator, expected):
    raw = coordinator.device.sys_info
    assert raw["mac"] == "02:00:00:00:00:01"
    assert raw["deviceId"] == "fixturekit-synthetic-plug"
    fixture = build_fixture(raw, RELAY_POLICY, profile="synthetic-tplink-switch")
    assert fixture["data"] == {"relay_state": expected}
    assert not audit_json(fixture)
    return fixture


class Peer(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(4)
        try:
            while True:
                header = self.rfile.read(4)
                if len(header) != 4: return
                size = struct.unpack("!I", header)[0]
                if not 1 <= size <= 16384: return
                raw = self.rfile.read(size)
                if len(raw)!=size: return
                request = json.loads(XorEncryption.decrypt(raw))
                response = {}
                with self.server.lock:
                    self.server.requests += 1
                    if self.server.fault:
                        return
                    for module, calls in request.items():
                        response[module] = {}
                        for name, arg in calls.items():
                            result = {"err_code": -1}
                            if (module, name) == ("system", "get_sysinfo"):
                                result = {"err_code":0,"type":"IOT.SMARTPLUGSWITCH","model":"HS100(US)","alias":"FixtureKit Synthetic Plug","mac":"02:00:00:00:00:01","deviceId":"fixturekit-synthetic-plug","hw_ver":"1.0","sw_ver":"1.0.0","dev_name":"Wi-Fi Smart Plug","feature":"TIM","relay_state":self.server.relay,"led_off":0,"rssi":-50}
                            elif (module,name)==("time","get_timezone"):
                                result={"err_code":0,"index":0}
                            elif (module,name)==("time","get_time"):
                                result={"err_code":0,"year":2026,"month":12,"mday":2,"hour":12,"min":0,"sec":0}
                            elif (module,name)==("system","set_relay_state") and arg.get("state") in (0,1):
                                self.server.relay=arg["state"]; result={"err_code":0}
                            response[module][name]=result
                self.wfile.write(XorEncryption.encrypt(json.dumps(response)))
        except (OSError, ValueError): return

class Server(socketserver.ThreadingTCPServer):
    daemon_threads=True
    def __init__(self):
        self.lock=threading.Lock(); self.requests=0; self.relay=0; self.fault=False
        super().__init__(("127.0.0.1",0),Peer)

@pytest.mark.asyncio
async def test_lifecycle(hass, socket_enabled):
    stable = os.environ.get("FIXTUREKIT_TPLINK_STABLE", "0")
    assert stable in ("0", "1")
    assert version("iot-fixturekit") == ("0.1.0a9" if stable == "1" else "0.1.0a8")
    ha_version = "2026.12.0" if stable == "1" else "2026.12.0b6"
    assert version("homeassistant") == ha_version
    assert version("pytest-homeassistant") == ha_version
    assert version("python-kasa") == "0.13.0"
    assert version("av") == "19.0.2"
    assert version("Pillow") == "13.0.0"
    pytest_socket.socket_allow_hosts(["127.0.0.1"], allow_unix_socket=True)
    server=Server()
    thread=threading.Thread(target=server.serve_forever,daemon=True); thread.start()
    entry=MockConfigEntry(domain="tplink",title="FixtureKit Synthetic Plug",unique_id="02:00:00:00:00:01",version=1,minor_version=5,data={"host":"127.0.0.1","port":server.server_address[1]})
    entry.add_to_hass(hass)
    observations = []

    def observe_projection(stage, coordinator, expected):
        fixture = assert_projected_relay(coordinator, expected)
        observations.append({"stage": stage, "state": hass.states.get(entity).state,
                             "available": coordinator.last_update_success,
                             "fixture": fixture})
    try:
        # Restrict pilot to switch, suppress discovery and unrelated media dependencies.
        hass.config.components.update({"network","ffmpeg","stream"})
        with patch.object(tplink,"PLATFORMS",[Platform.SWITCH]), patch.object(tplink,"async_discover_devices",AsyncMock(return_value={})):
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.LOADED
            entity="switch.fixturekit_synthetic_plug"
            assert hass.states.get(entity).state=="off"
            coordinator=entry.runtime_data.parent_coordinator
            observe_projection("initial", coordinator, 0)
            with server.lock: server.relay=1
            await coordinator.async_refresh()
            await hass.async_block_till_done()
            assert hass.states.get(entity).state=="on"
            observe_projection("external-on", coordinator, 1)
            await hass.services.async_call("switch", "turn_off", {"entity_id":entity}, blocking=True)
            await coordinator.async_refresh()
            assert server.relay==0
            observe_projection("service-off", coordinator, 0)
            assert hass.states.get(entity).state=="off"
            with server.lock: server.fault=True
            await asyncio.wait_for(coordinator.async_refresh(), timeout=25)
            assert hass.states.get(entity).state=="unavailable"
            assert not coordinator.last_update_success
            observe_projection("disconnected", coordinator, 0)
            with server.lock:
                server.fault=False
                server.relay=1
            await coordinator.async_refresh()
            assert hass.states.get(entity).state=="on"
            observe_projection("recovered", coordinator, 1)

            # Change the synthetic device without calling async_refresh:
            # require an actual scheduled poll to publish the new state.
            registry = entity_registry.async_get(hass)
            registered = registry.async_get(entity)
            assert registered is not None
            unique_id = registered.unique_id
            registry_id = registered.id
            await hass.async_block_till_done()
            changed = asyncio.Event()
            @callback
            def observe(event):
                state = event.data.get("new_state")
                if state is not None and state.entity_id == entity and state.state == "off":
                    changed.set()
            unsubscribe = hass.bus.async_listen("state_changed", observe)
            try:
                with server.lock:
                    requests_before = server.requests
                    server.relay = 0
                await asyncio.wait_for(changed.wait(), timeout=20)
                with server.lock:
                    assert server.requests > requests_before
                observe_projection("polled-off", coordinator, 0)
            finally:
                unsubscribe()

            assert await hass.config_entries.async_unload(entry.entry_id)
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.NOT_LOADED
            state=hass.states.get(entity)
            assert state.state=="unavailable" and state.attributes["restored"] is True
            with server.lock: requests=server.requests
            await asyncio.sleep(6)
            with server.lock:
                assert server.requests == requests
                server.relay = 1

            # Re-load the same entry and require a new network read, not a
            # cached state or a duplicate entity registration.
            assert await hass.config_entries.async_setup(entry.entry_id)
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.LOADED
            with server.lock:
                assert server.requests > requests
            assert hass.states.get(entity).state == "on"
            reloaded = entry.runtime_data.parent_coordinator
            assert reloaded is not coordinator
            observe_projection("reloaded-on", reloaded, 1)
            registered = registry.async_get(entity)
            assert registered is not None
            assert registered.unique_id == unique_id
            assert registered.id == registry_id
            assert await hass.config_entries.async_unload(entry.entry_id)
            await hass.async_block_till_done()
            assert entry.state is ConfigEntryState.NOT_LOADED
            assert hass.states.get(entity).state == "unavailable"
            trace_path = os.environ.get("FIXTUREKIT_TPLINK_TRACE")
            if trace_path:
                with Path(trace_path).open("x", encoding="utf-8") as handle:
                    json.dump({"schema_version": 1, "observations": observations},
                              handle, indent=2, sort_keys=True)
                    handle.write("\n")
    finally:
        if entry.state is ConfigEntryState.LOADED:
            with patch.object(tplink,"PLATFORMS",[Platform.SWITCH]):
                await hass.config_entries.async_unload(entry.entry_id)
        await asyncio.to_thread(server.shutdown)
        server.server_close()
        thread.join(timeout=2)
