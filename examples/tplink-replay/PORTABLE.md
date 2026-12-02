# FixtureKit offline switch replay

This portable example uses recorded synthetic observations from the
FixtureKit TP-Link research pilot. It is not a Home Assistant
integration or a device emulator.

With Python 3.12 and a trusted pip installation, open a terminal in
this directory. Install the exact published Alpha 8 wheel and test
tools in a new virtual environment.

Linux/macOS:

    python3.12 -m venv .venv
    .venv/bin/python -m pip install --require-hashes --only-binary :all: -r test-tools.txt -r published.txt
    .venv/bin/python -m pytest --disable-plugin-autoload -p iot_fixturekit.pytest_plugin -q examples/tplink-replay/test_switch_replay.py

Windows PowerShell (with Python 3.12 selected):

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary :all: -r test-tools.txt -r published.txt
    .\.venv\Scripts\python.exe -m pytest --disable-plugin-autoload -p iot_fixturekit.pytest_plugin -q examples/tplink-replay/test_switch_replay.py

Expected: nine passing tests. Installation needs network access;
the example itself does not. The disconnected observation retains
a cached relay value but is unavailable. The fixture audit runs
before the sample is used. The sample is synthetic, not real device data.

Trace SHA-256:
0469ef5118c31f76fb7e6be980df5a7b6c6b442ae9834abb8fd8e662a79be822

Source and scope:
https://github.com/FlyzDev/fixturekit/tree/main/examples/tplink-replay

This example is not sandboxed, and installation does not conduct
a fresh advisory scan. The initial interpreter and pip are trusted.

The example is distributed under Apache-2.0; see LICENSE.
