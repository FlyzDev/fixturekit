# Offline switch consumer replay

This is an example of using the published FixtureKit pytest hook and
a reviewed synthetic trace to test application behavior without Home
Assistant, python-kasa, a device, or network requests during the tests.

From a trusted source checkout, in a disposable Python environment:

    python -m pip install "iot-fixturekit[pytest]==0.1.0a8"
    python -m pytest examples/tplink-replay/test_switch_replay.py -q

The example audits the trace, validates its seven observations and
checks a small consumer mapping. Two additional checks demonstrate
that cached ON data is not fresh and that an invalid availability
change is rejected. The consumer mapping is example application code,
not the actual HA integration or a general protocol replay engine.
No real device data is required.

The bundled trace was observed in the scoped research lifecycle.
Local macOS and both hosted jobs of run 46902518783 at
989ebbf69fef27151ad8755e44f65332900549da produced byte-identical
switch-trace.json files. SHA-256:
0469ef5118c31f76fb7e6be980df5a7b6c6b442ae9834abb8fd8e662a79be822.
The hosted nine-file evidence bundles passed offline verification.
These are first-party observations, not an independent attestation.
The historical producer used a pre-release HA environment. Stable HA
2026.12.0 with published Alpha 9 reproduced the exact trace on Linux
and macOS (run 46953164577). The offline consumer requires no HA; its
portable Alpha 8 example remains unchanged. The nine checks passed against the exact published
Alpha 8 wheel in a separate macOS Python 3.12 environment.

See the [producer research guide](../tplink-lifecycle/README.md) for
scope, provenance limitations and the live research command.

## Published-wheel rehearsal

The source checkout also contains a read-only consumer rehearsal:

    python scripts/run_published_switch_consumer.py --output-dir switch-consumer

Use Python 3.12 with pip and a new output directory. This copies only
the sample, example test, validation script and lock into the new
directory. It installs the exact published wheel and hash-locked
release test tools, verifies the trace hash and installed package
location, and runs the nine checks outside the repository. No HA is
installed. Network access is needed for installation; the tests
themselves use only local synthetic observations. The output includes
a disposable virtual environment which can be removed after use.
This is not a sandbox, and does not perform a fresh advisory scan.
The manual published consumer CI workflow runs the same rehearsal
on Linux, macOS and Windows.

## Portable export

    python scripts/run_published_switch_consumer.py --export-only --output-dir portable-switch-example

This creates a seven-file example (including the license) without installing anything. It can
be copied to another machine without the source repository. Follow
its included README to install the hash-locked dependencies and
run the tests. The manual consumer smoke workflow publishes the
portable example as a seven-day CI artifact from its Linux job.

The public site also hosts a deterministic [portable ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-switch-replay-a8.zip) and [checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-switch-replay-a8.zip.sha256), checked against the current exporter by CI.
