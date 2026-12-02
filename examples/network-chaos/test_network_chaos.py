"""Optional Toxiproxy pilot: synthetic HTTP on loopback only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import subprocess
import threading
import time
import unittest

from iot_fixturekit import build_fixture
from iot_fixturekit.audit import audit_json


class SensorHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        body = json.dumps({"temperature": 21.2}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def log_message(self, *_args):
        pass


def ephemeral_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class LoopbackProxyCase(unittest.TestCase):
    def make_sensor(self):
        return ThreadingHTTPServer(("127.0.0.1", 0), SensorHandler)

    def setUp(self):
        binary = Path(os.environ["FIXTUREKIT_TOXIPROXY"]).resolve(strict=True)
        self.sensor = self.make_sensor()
        self.addCleanup(self.sensor.server_close)
        thread = threading.Thread(target=self.sensor.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(self.sensor.shutdown)
        self.api_port = ephemeral_port()
        self.token = secrets.token_hex(24)
        env = {**os.environ, "TOXIPROXY_AUTH_TOKEN": self.token}
        self.process = subprocess.Popen(
            [str(binary), "-host", "127.0.0.1", "-port", str(self.api_port)],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.addCleanup(self.stop_proxy)
        for _ in range(100):
            if self.process.poll() is not None:
                self.fail("proxy exited before startup")
            try:
                self.api("GET", "/version")
                break
            except OSError:
                time.sleep(0.05)
        else:
            self.fail("proxy did not start")
        created = self.api("POST", "/proxies", {
            "name": "fixturekit-demo", "listen": "127.0.0.1:0",
            "upstream": f"127.0.0.1:{self.sensor.server_address[1]}",
            "enabled": True,
        })
        host, port = created["listen"].rsplit(":", 1)
        self.assertEqual(host, "127.0.0.1")
        self.port = int(port)

    def stop_proxy(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)

    def api(self, method, path, data=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.api_port, timeout=2)
        try:
            connection.request(method, path,
                               body=json.dumps(data) if data is not None else None,
                               headers={"Content-Type": "application/json",
                                        "Authorization": "Bearer " + self.token})
            response = connection.getresponse()
            body = response.read()
            self.assertIn(response.status, (200, 201, 204))
            return json.loads(body) if body else None
        finally:
            connection.close()

    def toxic(self, kind, attrs):
        self.api("POST", "/proxies/fixturekit-demo/toxics", {
            "name": "demo-fault", "type": kind, "stream": "downstream",
            "toxicity": 1.0, "attributes": attrs,
        })

    def clear(self):
        self.api("DELETE", "/proxies/fixturekit-demo/toxics/demo-fault")


class NetworkChaosTests(LoopbackProxyCase):
    def read_sensor(self, timeout=3):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            connection.request("GET", "/state")
            response = connection.getresponse()
            self.assertEqual(response.status, 200)
            raw = json.loads(response.read())
        finally:
            connection.close()
        fixture = build_fixture(raw, {"type": "object", "fields": {
            "temperature": {"type": "number", "min": -50, "max": 100},
        }}, profile="synthetic-chaos")
        self.assertFalse(audit_json(fixture))
        return fixture["data"]

    def test_latency_and_recovery(self):
        baseline = self.read_sensor()
        self.toxic("latency", {"latency": 400, "jitter": 0})
        start = time.monotonic()
        self.assertEqual(self.read_sensor(), baseline)
        self.assertGreaterEqual(time.monotonic() - start, 0.30)
        self.clear()
        self.assertEqual(self.read_sensor(), baseline)

    def test_read_timeout_and_recovery(self):
        baseline = self.read_sensor()
        self.toxic("timeout", {"timeout": 0})
        with self.assertRaises(TimeoutError):
            self.read_sensor(timeout=0.3)
        self.clear()
        self.assertEqual(self.read_sensor(), baseline)

    def test_disconnect_and_recovery(self):
        baseline = self.read_sensor()
        self.api("POST", "/proxies/fixturekit-demo", {"enabled": False})
        with self.assertRaises(ConnectionError):
            self.read_sensor(timeout=1)
        self.api("POST", "/proxies/fixturekit-demo", {"enabled": True})
        self.assertEqual(self.read_sensor(), baseline)


if __name__ == "__main__":
    unittest.main()
