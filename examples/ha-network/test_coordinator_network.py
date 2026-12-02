"""Home Assistant coordinator lifecycle with a real Kasa transport on loopback."""
import asyncio
import logging
from pathlib import Path
import sys
import tempfile

from homeassistant.core import HomeAssistant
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
