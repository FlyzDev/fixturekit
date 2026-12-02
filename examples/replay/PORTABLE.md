# FixtureKit synthetic response replay starter

This small, source-only test example uses Python 3.12 and the exact
published FixtureKit Alpha 9 wheel. No Home Assistant, device, account,
network transport or source checkout is needed for the tests.

Linux/macOS:

    python3.12 -m venv .venv
    .venv/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    .venv/bin/python -m unittest discover -v

Windows PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    .\.venv\Scripts\python.exe -m unittest discover -v

Package installation requires internet access. Test execution uses only
synthetic response frames and an ordered session double, never real HTTP.
Review the source before running it. Copy the helper and adapt the explicit
projection policy and request matching to your existing test boundary.
Do not record real traffic or include credentials. A clean audit is not
a privacy guarantee. This example is not a supported public Core API,
general HTTP replay engine or device emulator.

The exact shared helper is also used in first-party Cosa and Tapo tests.
The local provenance regression detects unintended byte changes; it is
not a signature or independent attestation.
