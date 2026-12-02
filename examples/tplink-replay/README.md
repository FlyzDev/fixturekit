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
The live producer requires a pre-release HA environment; the offline
consumer does not. The nine checks passed against the exact published
Alpha 8 wheel in a separate macOS Python 3.12 environment.

See the [producer research guide](../tplink-lifecycle/README.md) for
scope, provenance limitations and the live research command.
