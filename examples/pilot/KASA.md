# Kasa/Tapo post-masking pilot (development source)

The optional `kasa` profile checks six exact pairing-related JSON keys:
`setup_code`, `setup_payload`, `mfi_setup_code`, `mfi_setup_id`,
`mfi_token_token`, and `mfi_token_uuid`. It accepts missing/null values,
explicit redaction placeholders and restricted zero-only masks with
separators. It does not recognize every possible mask or validate pairing
code formats. Generic rules remain active; existing MAC placeholders may
need separately reviewed exact-path policies.

Install the development source in a disposable virtual environment, then:

    python -m pip install .
    iot-fixture-audit --profile kasa examples/pilot/kasa-style-fixture.json

This profile is not in the published alpha 3. The sample is synthetic, not
a complete protocol fixture. Do not use it to connect to a device.

## First-party compatibility evidence

Against python-kasa commit
[84eacf432ef809d36e6184cbc292697daa89f193](https://github.com/python-kasa/python-kasa/tree/84eacf432ef809d36e6184cbc292697daa89f193)
(version 0.13.0), we installed the pinned library in a disposable Python
3.12 environment. We invoked the actual `redact_data` and
`devtools.dump_devinfo._wrap_redactors` with the SMART and legacy IOT
redactor mappings on synthetic data only.

Both variants rejected unmasked sample fields, accepted the zero-masked
result, preserved a model and boolean state, left the original input
unchanged, and rejected a deliberately reinserted synthetic unmasked
pairing field. No full upstream test suite or actual device was used.

Keep upstream fixture tooling and manual review. This narrow profile does
not inspect all serials, device IDs, network data, maps or credentials.
No upstream endorsement, independent review or privacy guarantee is claimed.
