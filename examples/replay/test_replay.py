"""Synthetic, offline example using FixtureKit projection and VCR.py."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aiohttp
import vcr
from vcr.errors import CannotOverwriteExistingCassetteException
from iot_fixturekit import build_fixture

URL = "https://device.example.invalid/api/state"
POLICY = {"type": "object", "fields": {
    "temperature": {"type": "number", "min": -50, "max": 100},
}}


def make_cassette(path):
    fixture = build_fixture(
        {"temperature": 21.2, "unneeded": "demo"},
        POLICY, profile="synthetic-replay",
    )
    cassette = {"version": 1, "interactions": [{
        "request": {"method": "GET", "uri": URL, "body": None, "headers": {}},
        "response": {
            "status": {"code": 200, "message": "OK"},
            "headers": {"Content-Type": ["application/json"]},
            "body": {"string": json.dumps(fixture["data"], sort_keys=True)},
        },
    }]}
    Path(path).write_text(json.dumps(cassette, sort_keys=True), encoding="utf-8")


class ReplayTests(unittest.IsolatedAsyncioTestCase):
    async def test_projected_response_replays_without_network(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            make_cassette(path)
            original = path.read_bytes()
            with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")), \
                 patch("socket.socket.connect", side_effect=AssertionError("Unexpected connect")), \
                 vcr.use_cassette(str(path), serializer="json", record_mode="none") as recorded:
                async with aiohttp.ClientSession() as session:
                    async with session.get(URL) as response:
                        self.assertEqual(response.status, 200)
                        self.assertEqual(await response.json(), {"temperature": 21.2})
                self.assertEqual(recorded.play_count, 1)
                self.assertTrue(recorded.all_played)
            self.assertEqual(path.read_bytes(), original)

    async def test_unmatched_request_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            make_cassette(path)
            original = path.read_bytes()
            with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")), \
                 patch("socket.socket.connect", side_effect=AssertionError("Unexpected connect")), \
                 vcr.use_cassette(str(path), serializer="json", record_mode="none") as recorded:
                async with aiohttp.ClientSession() as session:
                    with self.assertRaises(CannotOverwriteExistingCassetteException):
                        await session.get(URL + "/unknown")
                self.assertEqual(recorded.play_count, 0)
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
