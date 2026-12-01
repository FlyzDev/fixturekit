# Try FixtureKit in five minutes

This is an experimental developer utility, not a Home Assistant integration.
It checks local test fixtures and can convert a Tuya diagnostics download into
a local review candidate. No account, cloud service or device access required.

## Install the published alpha

In a virtual environment:

    python -m pip install "https://github.com/FlyzDev/fixturekit/releases/download/v0.1.0a2/iot_fixturekit-0.1.0a2-py3-none-any.whl"

To follow the synthetic examples, clone the public source at the release tag:

    git clone --branch v0.1.0a2 https://github.com/FlyzDev/fixturekit.git
    cd fixturekit

The release page includes SHA256 checksums. PyPI publication is pending.

## Alternatively, install from source

From a checkout of https://github.com/FlyzDev/fixturekit:

    python -m venv .venv
    . .venv/bin/activate
    python -m pip install '.[pytest]'

Windows: activate with the appropriate script under .venv/Scripts.
A PyPI release is not yet available.

## First successful check

    iot-fixture-audit --profile tuya examples/synthetic-tuya-fixture.json

Exit 0 means no findings under these limited rules, not that data is safe to share.

## Convert a synthetic diagnostic

    mkdir -p raw/review
    iot-fixture-tuya examples/synthetic-tuya-diagnostics.json --output-dir raw/review
    iot-fixture-audit --profile tuya raw/review/cz_DemoPlug01.json

Review every field before sharing any real diagnostic. Never commit raw inputs.
The converter refuses to overwrite existing files.

## Add a check to your own tests

After installing the optional pytest extra:

```python
def test_device_fixture(iot_fixture_check):
    iot_fixture_check("tests/fixtures/device.json", profile="tuya")
```

Use the generic profile for non-Tuya data. An explicit JSON policy can permit
a known synthetic MAC placeholder at one specific field (see examples/pilot).
Do not copy real identifiers into policies.

## Tell us whether it helped

Try only synthetic or explicitly authorized inputs. Report the workflow,
expected behavior, rule IDs, Python version, and a minimal synthetic sample.
Do not attach actual device diagnostics or private identifiers. For a suspected
security issue, follow SECURITY.md rather than a public issue.

Useful pilot feedback: setup time, number of manual operations avoided,
false positives, missed checks, and whether the existing tests still pass.
