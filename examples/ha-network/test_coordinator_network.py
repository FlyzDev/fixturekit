"""Home Assistant coordinator lifecycle with a real Kasa transport on loopback."""
import asyncio
from datetime import timedelta
import logging
from pathlib import Path
import sys
import tempfile

from homeassistant.core import HomeAssistant, callback
from homeassistant.config_entries import ConfigEntries
from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.entity_platform import EntityPlatform
from homeassistant.helpers import entity_registry, device_registry
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity, DataUpdateCoordinator, UpdateFailed,
)
from kasa import DeviceConfig
from kasa.exceptions import KasaException
from kasa.protocols import IotProtocol
from kasa.transports import XorTransport

from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "network-chaos"))
from test_kasa_network import EnergyServer, SyntheticEnergyPeer, REQUEST, POLICY
from test_network_chaos import LoopbackProxyCase


class SyntheticPowerEntity(CoordinatorEntity, SensorEntity):
    _attr_name = "Synthetic power"
    _attr_native_unit_of_measurement = "mW"

    @property
    def native_value(self):
        return self.coordinator.data["power_mw"]


class CoordinatorNetworkTests(LoopbackProxyCase):
    def make_sensor(self):
        return EnergyServer(("127.0.0.1", 0), SyntheticEnergyPeer)

    async def exercise(self, fault):
        with tempfile.TemporaryDirectory(prefix="fixturekit-ha-network-") as directory:
            hass = HomeAssistant(directory)
            client = IotProtocol(transport=XorTransport(config=DeviceConfig(
                host="127.0.0.1", port_override=self.port, timeout=1)))

            async def update():
                try:
                    raw = await client.query(REQUEST, retry_count=0)
                except KasaException as exc:
                    raise UpdateFailed("synthetic transport unavailable") from exc
                fixture = build_fixture(raw["emeter"]["get_realtime"], POLICY,
                                        profile="synthetic-ha-network")
                self.assertFalse(audit_json(fixture))
                return fixture["data"]

            coordinator = DataUpdateCoordinator(
                hass, logging.getLogger(__name__), config_entry=None,
                name="synthetic-energy", update_method=update)
            entity = CoordinatorEntity(coordinator)
            observations = []
            unsubscribe = coordinator.async_add_listener(
                lambda: observations.append((entity.available, coordinator.data)))
            try:
                await coordinator.async_refresh()
                self.assertTrue(entity.available)
                self.assertEqual(coordinator.data, {"power_mw": 12500})
                if fault == "timeout":
                    self.toxic("timeout", {"timeout": 0})
                else:
                    self.api("POST", "/proxies/fixturekit-demo", {"enabled": False})
                await coordinator.async_refresh()
                self.assertFalse(entity.available)
                self.assertFalse(coordinator.last_update_success)
                self.assertIsInstance(coordinator.last_exception, UpdateFailed)
                self.assertEqual(coordinator.data, {"power_mw": 12500})
                if fault == "timeout":
                    self.clear()
                else:
                    self.api("POST", "/proxies/fixturekit-demo", {"enabled": True})
                self.sensor.power_mw = 25000
                await coordinator.async_refresh()
                self.assertTrue(entity.available)
                self.assertTrue(coordinator.last_update_success)
                self.assertEqual(coordinator.data, {"power_mw": 25000})
                self.assertEqual(observations, [
                    (True, {"power_mw": 12500}),
                    (False, {"power_mw": 12500}),
                    (True, {"power_mw": 25000}),
                ])
            finally:
                unsubscribe()
                await coordinator.async_shutdown()
                await client.close()
                await hass.async_stop(force=True)

    def test_timeout_availability_recovery(self):
        asyncio.run(self.exercise("timeout"))

    def test_disconnect_availability_recovery(self):
        asyncio.run(self.exercise("disconnect"))


    async def scheduled_exercise(self):
        with tempfile.TemporaryDirectory(prefix="fixturekit-ha-scheduled-") as directory:
            hass = HomeAssistant(directory)
            hass.config_entries = ConfigEntries(hass, {})
            await hass.config_entries.async_initialize()
            device_registry.async_setup(hass)
            await device_registry.async_load(hass)
            await entity_registry.async_load(hass)
            logger = logging.getLogger(__name__)
            client = IotProtocol(transport=XorTransport(config=DeviceConfig(
                host="127.0.0.1", port_override=self.port, timeout=1)))

            async def update():
                try:
                    raw = await client.query(REQUEST, retry_count=0)
                except KasaException as exc:
                    raise UpdateFailed("synthetic transport unavailable") from exc
                fixture = build_fixture(raw["emeter"]["get_realtime"], POLICY,
                                        profile="synthetic-ha-network")
                self.assertFalse(audit_json(fixture))
                return fixture["data"]

            coordinator = DataUpdateCoordinator(
                hass, logger, config_entry=None, name="synthetic-power",
                update_method=update, update_interval=timedelta(seconds=2))
            platform = EntityPlatform(hass=hass, logger=logger, domain="sensor",
                platform_name="fixturekit_test", platform=None,
                scan_interval=timedelta(seconds=30), entity_namespace=None)
            entity = SyntheticPowerEntity(coordinator)
            events = asyncio.Queue()

            @callback
            def changed(event):
                if event.data["entity_id"] == entity.entity_id:
                    state = event.data["new_state"]
                    if state is not None:
                        events.put_nowait(state.state)

            async def expect(value):
                async with asyncio.timeout(10):
                    while True:
                        if await events.get() == value:
                            self.assertEqual(hass.states.get(entity.entity_id).state, value)
                            return

            unsubscribe = hass.bus.async_listen("state_changed", changed)
            try:
                await coordinator.async_refresh()
                await platform.async_add_entities([entity])
                await expect("12500")
                self.assertEqual(self.sensor.request_count(), 1)
                self.toxic("timeout", {"timeout": 0})
                await expect(STATE_UNAVAILABLE)
                self.assertEqual(coordinator.data, {"power_mw": 12500})
                self.clear()
                self.sensor.power_mw = 25000
                await expect("25000")
                self.assertTrue(coordinator.last_update_success)
                self.assertGreaterEqual(self.sensor.request_count(), 3)
                await platform.async_reset()
                self.assertIsNone(hass.states.get(entity.entity_id))
                requests = self.sensor.request_count()
                await asyncio.sleep(3)
                self.assertEqual(self.sensor.request_count(), requests)
            finally:
                unsubscribe()
                await platform.async_reset()
                await coordinator.async_shutdown()
                await client.close()
                await hass.async_stop(force=True)

    def test_scheduled_state_publication_and_unload(self):
        asyncio.run(self.scheduled_exercise())
