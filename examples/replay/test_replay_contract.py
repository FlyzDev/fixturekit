"""Same response sequence, two explicitly different offline transports."""
from collections import deque
from dataclasses import FrozenInstanceError
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import aiohttp
import vcr
from vcr.errors import CannotOverwriteExistingCassetteException
from iot_fixturekit import FixtureError

from replay_contract import fault_frame, reviewed_json_frame

URL = "https://device.example.invalid/api/state"
POLICY = {"type": "object", "fields": {
    "temperature": {"type": "number", "min": -50, "max": 100},
}}


class SessionDouble:
    """Minimal ordered response double, not a real HTTP implementation."""
    def __init__(self, frames):
        self.frames = deque(frames)

    async def get(self, url):
        if url != URL or not self.frames:
            raise AssertionError("unexpected replay request")
        frame = self.frames.popleft()
        return frame.status, frame.body


class ReplayContractTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.success = reviewed_json_frame(
            {"temperature": 21.2, "unselected": "synthetic"}, POLICY,
            profile="synthetic-replay")
        self.frames = (fault_frame("unavailable"), self.success,
                       fault_frame("malformed-json"), self.success)

    def test_success_projection_and_audit(self):
        self.assertEqual(json.loads(self.success.body), {"temperature": 21.2})
        self.assertEqual(self.success.status, 200)
        with self.assertRaises(FrozenInstanceError):
            self.success.status = 201
        with self.assertRaises(FixtureError):
            reviewed_json_frame({"temperature": "21.2"}, POLICY,
                                profile="synthetic-replay")
        with self.assertRaises(FixtureError):
            reviewed_json_frame({"temperature": 21}, POLICY,
                                profile="synthetic-replay", envelope="events")

    def test_event_envelope(self):
        policy = {"type": "array", "max_items": 2, "items": {
            "type": "object", "fields": {"name": {"type": "enum",
                "values": ["singleClick", "rotation"]}}}}
        frame = reviewed_json_frame([{"name": "singleClick"}], policy,
                                    profile="events", envelope="events")
        self.assertEqual(json.loads(frame.body), {"events": [{"name": "singleClick"}]})

    def test_findings_and_unknown_fault_rejected(self):
        policy = {"type": "object", "fields": {
            "password": {"type": "enum", "values": ["SYNTHETIC_ONLY"]}}}
        with self.assertRaisesRegex(FixtureError, "^replay audit findings$"):
            reviewed_json_frame({"password": "SYNTHETIC_ONLY"}, policy,
                                profile="synthetic-replay")
        with self.assertRaisesRegex(FixtureError, "^unsupported replay fault$"):
            fault_frame("other")

    async def test_ordered_session_double(self):
        session = SessionDouble(self.frames)
        with self.assertRaisesRegex(AssertionError, "^unexpected replay request$"):
            await session.get(URL + "/different")
        self.assertEqual(len(session.frames), len(self.frames))
        observed = [await session.get(URL) for _ in self.frames]
        self.assertEqual(observed, [(f.status, f.body) for f in self.frames])
        self.assertFalse(session.frames)
        with self.assertRaises(AssertionError):
            await session.get(URL)

    async def test_vcr_no_record_same_request_sequence(self):
        interactions = [{"request": {"method": "GET", "uri": URL,
                         "body": None, "headers": {}},
                         "response": {"status": {"code": f.status,
                         "message": str(f.status)},
                         "headers": {"Content-Type": ["application/json"]},
                         "body": {"string": f.body}}} for f in self.frames]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            path.write_text(json.dumps({"version": 1, "interactions": interactions}))
            original = path.read_bytes()
            with patch("socket.getaddrinfo", side_effect=AssertionError("Unexpected DNS")), \
                 patch("socket.socket.connect", side_effect=AssertionError("Unexpected connect")), \
                 vcr.use_cassette(str(path), serializer="json", record_mode="none",
                                  match_on=("method", "uri", "body"),
                                  allow_playback_repeats=False) as tape:
                async with aiohttp.ClientSession() as session:
                    with self.assertRaises(CannotOverwriteExistingCassetteException):
                        await session.get(URL + "/different")
                    self.assertEqual(tape.play_count, 0)
                    observed = []
                    for _ in self.frames:
                        async with session.get(URL) as response:
                            observed.append((response.status, await response.text()))
                    self.assertEqual(observed, [(f.status, f.body) for f in self.frames])
                    self.assertEqual(tape.play_count, len(self.frames))
                    self.assertTrue(tape.all_played)
                    with self.assertRaises(CannotOverwriteExistingCassetteException):
                        await session.get(URL)
            self.assertEqual(path.read_bytes(), original)
