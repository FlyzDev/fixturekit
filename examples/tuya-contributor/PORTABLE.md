# FixtureKit Tuya contributor starter (Alpha 9)

A small experimental source-only tool for preparing a local review
candidate. It adds the four exact media/alarm mask checks from Tuya
Device Handlers revision 72a24cb to published Alpha 9 conversion.
No Home Assistant, device, account or repository checkout needed.

Verify the ZIP checksum before extraction; review the source before
running. In the extracted directory, using Python 3.12:

Linux/macOS:

    python3.12 -m venv .venv
    .venv/bin/python -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    mkdir tuya-review
    .venv/bin/python prepare_tuya.py diagnostic.json --output-dir tuya-review
    .venv/bin/python -m unittest discover -v

Windows PowerShell:

    py -3.12 -m venv .venv
    .\.venv\Scripts\python.exe -m pip install --require-hashes --only-binary=:all: --no-deps -r requirements.txt
    mkdir tuya-review
    .\.venv\Scripts\python.exe prepare_tuya.py diagnostic.json --output-dir tuya-review
    .\.venv\Scripts\python.exe -m unittest discover -v

Expect candidate-written and manual_review_required true. Inspect
tuya-review/cz_DemoPlug01.json. Existing files are never overwritten.
Repeat the command to see exit 2. For a negative example use a new
review directory and diagnostic-rejected.json instead: expect exit 1,
tuya-upstream-media-mask and no generated file.

The examples are wholly synthetic. Package installation needs internet;
the helper and tests run locally. Unknown fields may contain private
information. This is not an anonymizer or privacy certification.
Keep upstream fixture checks and manual review; do not use real
diagnostics in this trial or automatically copy output into Git.
No upstream endorsement or independent adoption is claimed.
Report workflow feedback at https://github.com/FlyzDev/fixturekit/issues/1.
