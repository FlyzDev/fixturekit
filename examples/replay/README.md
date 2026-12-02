# Offline HTTP replay with FixtureKit and VCR.py

This experimental repository example combines the published FixtureKit alpha
with the existing VCR.py HTTP replay engine. It is not a new core CLI
feature and does not add runtime dependencies to FixtureKit.

Python 3.11+ is required by the selected replay dependencies; tested on
Python 3.13. In a clean virtual environment, from the repository root:

    python -m pip install -r examples/replay/requirements.txt
    python -m unittest discover -s examples/replay -v

The tests project a wholly synthetic temperature response using FixtureKit,
create a temporary JSON VCR cassette with an explicitly chosen synthetic
endpoint, and replay it through aiohttp. The example uses VCR's record_mode
none, checks unmatched requests fail, asserts the cassette remains unchanged,
and mocks normal socket connection and DNS paths during replay.

This is not a general network sandbox, arbitrary HAR converter, capture
tool, or production device simulator. No real device or service is used.
Never include raw diagnostics or account data in a cassette. Review fixture
data and metadata before sharing. The example requires no network at test
execution; dependency installation requires package access.

## Upstream projects

- [VCR.py](https://github.com/kevin1024/vcrpy) (MIT) provides replay.
- [aiohttp](https://github.com/aio-libs/aiohttp) (Apache-2.0) is the test client.

The example uses the published packages via their public APIs; no upstream
code is vendored. Exact direct versions are pinned for this experiment,
not a fully locked transitive environment or a security certification.

## First-party consumer example

The [Cosa API client replay suite](https://github.com/FlyzDev/cosa-ha/tree/main/replay_tests)
uses this approach through an actual integration's read-only client, including
HTTP error mapping, malformed JSON, type changes, sequential failure/recovery,
and request-body matching. Ten local consumer cases passed. This is
first-party evidence, not independent adoption or full hardware emulation.

## Shared synthetic response contract

The Cosa VCR.py suite and Tapo ordered session double use different
transport boundaries. The common source-only helper replay_contract.py
provides immutable response frames, reviewed JSON projection with an
optional events envelope, a second audit of the final response body,
and fixed unauthorized, unavailable and malformed-JSON fault frames.

A consumer adapter must:

- Use only reviewed synthetic inputs and fixed synthetic request metadata.
- Match the intended request (method, endpoint and relevant query/body).
- Return repeated requests' responses in the declared sequence.
- Reject unmatched and exhausted requests without real network fallback.
- Assert complete response consumption and the consumer's actual outcomes.
- Keep reviewed fixtures unchanged; never record raw production traffic.

The local contract tests execute the same repeated-request sequence through
VCR.py and a minimal ordered session double. VCR uses record_mode none,
no playback repeats and explicit method/URI/body matching. This does not
establish strict global ordering for different VCR request identities.
The minimal session double is not an HTTP transport.

The existing Cosa and Tapo suites now import exact, test-only copies
of the shared helper from revision 7a48e9b (Cosa c992f93, Tapo eced872).
Each records the source revision and SHA-256 in REPLAY_CONTRACT.md.
Both consumers passed hosted acceptance of the helper migration.
Offline provenance checks now enforce the exact reviewed digest
(Cosa 85d0bca, Tapo dd85117); their new hosted runs remain pending.
The copies require deliberate synchronization on updates. The helper
is experimental example code, not a public Core API or a general replay
engine. No additional dependencies are needed beyond the example lock.

The [portable response replay starter](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip) and [checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-response-replay-a9.zip.sha256) contain four standalone tests using only the exact published Alpha 9 wheel. The VCR.py example remains separate. Recreate or verify the ZIP with scripts/export_replay_starter.py; use --write only for an intentional update.
