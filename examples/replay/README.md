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
