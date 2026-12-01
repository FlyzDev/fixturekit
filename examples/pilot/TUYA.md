# Tuya fixture loader compatibility pilot

This example is independently constructed synthetic data, not a device capture
or a fixture supplied by the Tuya Device Handlers maintainers.

FixtureKit 0.1.0a1 was tested against the actual test helper
`create_device` in [Tuya Device Handlers](https://github.com/home-assistant-libs/tuya-device-handlers/blob/16898b08495f290abeaa3a749b7df8b4f8d29f57/tests/__init__.py)
at commit `16898b08495f290abeaa3a749b7df8b4f8d29f57`, using Python 3.12.14
and tuya-device-sharing-sdk 0.2.15.

From this repository, with the published alpha installed:

    mkdir -p raw/review
    iot-fixture-tuya examples/pilot/tuya-loader-diagnostics.json --output-dir raw/review
    iot-fixture-audit --profile tuya raw/review/cz_DemoPlug01.json

In an authorized disposable checkout of the pinned upstream test helper,
place the reviewed synthetic output under tests/fixtures/devices and run:

```python
from tests import create_device
device = create_device("cz_DemoPlug01.json")
assert device.product_id == "DemoPlug01"
assert device.category == "cz"
assert device.status["switch_1"] is True
assert device.status["device_info"] == ""
assert device.function["switch_1"].type == "Boolean"
```

All five assertions passed with the published wheel. The earlier minimal
demo illustrates the conversion only; this richer example includes the name
and product_name fields required by the pinned loader.

This is a narrow compatibility result, not a full upstream suite run,
maintainer endorsement, independent security audit or actual adoption.
Review all real data locally; do not upload raw diagnostics.
