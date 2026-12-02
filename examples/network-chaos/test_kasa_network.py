"""Real pinned python-kasa transport against a synthetic loopback peer only."""
import asyncio
from importlib.metadata import version
import json
import socketserver
import struct
import time

from kasa import DeviceConfig
from kasa.exceptions import KasaException, TimeoutError as KasaTimeoutError
from kasa.protocols import IotProtocol
from kasa.transports import XorTransport
from kasa.transports.xortransport import XorEncryption

from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json
from test_network_chaos import LoopbackProxyCase

REQUEST = {"emeter": {"get_realtime": {}}}
POLICY = {"type": "object", "fields": {
    "power_mw": {"type": "integer", "min": 0, "max": 100000},
}}


class SyntheticEnergyPeer(socketserver.StreamRequestHandler):
    def handle(self):
        self.request.settimeout(3)
        try:
            while True:
                header = self.rfile.read(4)
                if len(header) != 4:
                    return
                size = struct.unpack("!I", header)[0]
                if not 1 <= size <= 4096:
                    return
                payload = self.rfile.read(size)
                if len(payload) != size or json.loads(XorEncryption.decrypt(payload)) != REQUEST:
                    return
                response = {"emeter": {"get_realtime": {
                    "err_code": 0, "power_mw": self.server.power_mw,
                }}}
                self.wfile.write(XorEncryption.encrypt(json.dumps(response)))
        except (OSError, ValueError):
            return


class EnergyServer(socketserver.ThreadingTCPServer):
    daemon_threads = True
    power_mw = 12500


class KasaNetworkTests(LoopbackProxyCase):
    def make_sensor(self):
        return EnergyServer(("127.0.0.1", 0), SyntheticEnergyPeer)

    async def exercise(self, fault):
        self.assertEqual(version("python-kasa"), "0.13.0")
        config = DeviceConfig(host="127.0.0.1", port_override=self.port, timeout=1)
        client = IotProtocol(transport=XorTransport(config=config))

        async def read():
            raw = await client.query(REQUEST, retry_count=0)
            fixture = build_fixture(raw["emeter"]["get_realtime"], POLICY, profile="synthetic-kasa-network")
            self.assertFalse(audit_json(fixture))
            return fixture["data"]["power_mw"]

        try:
            self.assertEqual(await read(), 12500)
            if fault == "latency":
                self.toxic("latency", {"latency": 400, "jitter": 0})
                started = time.monotonic()
                self.assertEqual(await read(), 12500)
                self.assertGreaterEqual(time.monotonic() - started, 0.30)
                self.clear()
            elif fault == "timeout":
                self.toxic("timeout", {"timeout": 0})
                with self.assertRaises(KasaTimeoutError):
                    await read()
                self.clear()
            elif fault == "disconnect":
                self.api("POST", "/proxies/fixturekit-demo", {"enabled": False})
                with self.assertRaises(KasaException):
                    await read()
                self.api("POST", "/proxies/fixturekit-demo", {"enabled": True})
            else:
                self.fail("unknown fault")
            # A changed value proves a fresh read, not a replay of the baseline.
            self.sensor.power_mw = 25000
            self.assertEqual(await read(), 25000)
        finally:
            await client.close()

    def test_kasa_latency(self):
        asyncio.run(self.exercise("latency"))

    def test_kasa_timeout(self):
        asyncio.run(self.exercise("timeout"))

    def test_kasa_disconnect(self):
        asyncio.run(self.exercise("disconnect"))
