# Tuya contributor helper (experimental)

Prepare a local review candidate from a synthetic diagnostic with one command.
This separate example uses the published FixtureKit Alpha 9 package and
preserves four media/alarm masking requirements from Tuya Device Handlers
[72a24cb](https://github.com/home-assistant-libs/tuya-device-handlers/blob/72a24cb344e8ba2abb507f601d5fb48c72d64f51/tests/test_fixtures.py).
It does not change the published Core or the upstream project.

For a no-checkout trial, download the [portable starter ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip) and [checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-tuya-contributor-a9.zip.sha256). Verify the archive and follow its README.

From the repository root, use an isolated Python 3.12 environment:

    python -m pip install iot-fixturekit==0.1.0a9
    mkdir tuya-review
    python examples/tuya-contributor/prepare_tuya.py examples/pilot/tuya-loader-diagnostics.json --output-dir tuya-review

Expected: candidate-written, manual_review_required true, and a new
cz_DemoPlug01.json. Existing files are never overwritten. Keep the original
input and upstream validation/tests. Do not write directly into a tracked
fixture directory without review. No device or account is required.

The helper uses Alpha 9 conversion and additionally refuses non-exact masks
for present alarm_message, alarm_msg, doorbell_pic and movement_detect_pic
status entries. It does not automatically redact those entries: the operator
must review and mask them explicitly. Exit 1 means a known audit or masking
rejection; exit 2 means invalid input or unwritable output. No candidate is
created on validation failure. Fixed diagnostics do not echo input values.
Unknown fields may still contain private data; passing checks never certifies
privacy or compatibility. Use only synthetic data for this evaluation.

    python -m unittest discover -s examples/tuya-contributor -v

Five tests passed with published Alpha 9, including 24 rejected mask
variants, four accepted exact masks, no overwrite and no raw marker in
failure output. The generated synthetic candidate also loaded through the
actual pinned upstream create_device function in the existing disposable
pilot environment; no live network or device calls. No independent review,
upstream change, full upstream suite or time-savings claim.

Public delivery accepted at checkpoint 295: Pages run [46944848905](https://github.com/FlyzDev/fixturekit/actions/runs/46944848905), ZIP/checksum/landing/llms bytes matched the checkout; fresh outside-checkout installation and all five tests passed. Hosted three-platform acceptance is tracked separately in [46945051851](https://github.com/FlyzDev/fixturekit/actions/runs/46945051851).

Hosted acceptance completed 3/3. See [workflow measurements](MEASUREMENTS.md) for the first-party manual extraction comparison and its limitations.

For a short voluntary maintainer evaluation, see [MAINTAINER_TRIAL.md](MAINTAINER_TRIAL.md).
