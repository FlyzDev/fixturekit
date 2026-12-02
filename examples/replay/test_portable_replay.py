"""Portable dependency-free transport example (apart from FixtureKit)."""
from collections import deque
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import unittest

from iot_fixturekit import FixtureError
from replay_contract import fault_frame, reviewed_json_frame

HELPER_SHA256 = "08ef7c58e90b6819b9c5ebb0c5dac98f22ddd36fce20ff719b0dd85cfa36c0aa"
REQUEST = ("GET", "/synthetic/state")
POLICY = {"type": "object", "fields": {
    "temperature": {"type": "number", "min": -50, "max": 100},
}}


class Replay:
    """An ordered test double with no transport fallback."""
    def __init__(self, frames):
        self.frames = deque(frames)

    def request(self, identity):
        if not self.frames or identity != self.frames[0][0]:
            raise AssertionError("unexpected replay request")
        return self.frames.popleft()[1]


def read_temperature(session):
    response = session.request(REQUEST)
    if response.status != 200:
        raise ValueError("synthetic service unavailable")
    return json.loads(response.body)["temperature"]


class PortableReplayTests(unittest.TestCase):
    def test_exact_helper_and_package(self):
        self.assertEqual(version("iot-fixturekit"), "0.1.0a9")
        path = Path(__file__).with_name("replay_contract.py")
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), HELPER_SHA256)

    def test_failure_recovery_and_complete_consumption(self):
        success = reviewed_json_frame({"temperature": 21.2, "unused": 3},
                                      POLICY, profile="synthetic-replay")
        self.assertEqual(json.loads(success.body), {"temperature": 21.2})
        session = Replay([(REQUEST, fault_frame("unavailable")),
                          (REQUEST, success)])
        with self.assertRaisesRegex(ValueError, "^synthetic service unavailable$"):
            read_temperature(session)
        self.assertEqual(read_temperature(session), 21.2)
        self.assertFalse(session.frames)
        with self.assertRaisesRegex(AssertionError, "^unexpected replay request$"):
            read_temperature(session)

    def test_wrong_request_does_not_consume(self):
        session = Replay([(REQUEST, fault_frame("unauthorized"))])
        with self.assertRaises(AssertionError):
            session.request(("POST", "/synthetic/state"))
        self.assertEqual(len(session.frames), 1)
        self.assertEqual(session.request(REQUEST).status, 401)
        self.assertFalse(session.frames)

    def test_invalid_projection_rejected(self):
        with self.assertRaises(FixtureError):
            reviewed_json_frame({"temperature": "21"}, POLICY,
                                profile="synthetic-replay")
