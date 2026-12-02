# FixtureKit mixed-profile audit starter

This synthetic example needs Python 3.12 and the exact published Alpha 9
wheel. It is not a Home Assistant integration and does not need a device,
account or repository checkout.

From the extracted directory on Linux/macOS:

    python3 -m venv .venv
    .venv/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    .venv/bin/python scripts/audit_groups.py fixturekit.json

On Windows PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    .\.venv\Scripts\python.exe scripts/audit_groups.py fixturekit.json

Expect four clean files across four groups. The initial installation needs
network access; the audit itself runs locally. Use reviewed synthetic
fixtures and policies only. A clean result does not certify privacy.

The included .github/workflows/fixture-audit.yml can be used in a new
repository after reviewing the workflow and adapting paths. The scripts
are examples, not installed Core commands. Keep group labels public;
never upload raw diagnostics or local file listings. No device or
cloud credentials are needed.
