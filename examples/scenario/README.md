# Shared climate recovery scenario (experimental v1)

A first end-to-end interoperability pilot. One declarative JSON scenario
drives the disposable HASS Test Data Creator lab, FixtureKit projection,
VCR.py replay and DeepDiff verification. It does not implement arbitrary
commands, URLs, scripts, device adapters or a general scenario runner.

The version-1 contract deliberately supports only the climate-recovery
kind: one native virtual climate sensor, one unavailable fault lasting
1–120 seconds, and recovery after advancing the fixture's clock. The
three states must be available, unavailable, available. Available states
must include a bounded numeric temperature; unavailable states omit it.
No extra fields are allowed. Numeric bounds are explicit; boolean numbers
are rejected. Manifest loading in the combined test uses FixtureKit's
bounded JSON reader. The clock duration applies to the HA lab; replay is
sequential rather than a real-time network simulation.

## Reproduce

Use Python 3.14.2+ and a disposable checkout, following the
[HA lab instructions](../ha-lab/README.md). Verify upstream revision
`a1576e495be9c84446c1b5864ce95d893f897c9e`.

From the FixtureKit repository root, with that virtual environment active:

    python -m pip install -r ha-lab-upstream/requirements_test.txt iot-fixturekit==0.1.0a6 vcrpy==9.4.2 deepdiff==9.2.1 cachebox==6.2.11 orderly-set==5.5.0
    python -m unittest discover -s examples/scenario -p test_contract.py -v
    mkdir -p ha-lab-upstream/tests/fixturekit_scenario
    touch ha-lab-upstream/tests/fixturekit_scenario/__init__.py
    cp examples/scenario/scenario_contract.py examples/scenario/climate-recovery.json examples/scenario/test_combined_scenario.py ha-lab-upstream/tests/fixturekit_scenario/
    cd ha-lab-upstream
    python -m pytest tests/fixturekit_scenario -q

The combined test checks device/entity cleanup, replay ordering, cassette
immutability and exact timeline equality; the expected fault removes the
temperature field and changes the status. It uses a reserved synthetic
endpoint, disables recording and mocks normal socket-connect/DNS paths.
This is not a general network sandbox. Do not use real account data or
a production Home Assistant instance.

Upstream engines are used via their public APIs and test fixtures:
[HASS Test Data Creator](https://github.com/stacknoise/hass-test-data-creator)
(Apache-2.0; copyright 2026 Anton Graichen-Hartl),
[VCR.py](https://github.com/kevin1024/vcrpy) (MIT),
[DeepDiff](https://github.com/qlustered/deepdiff) (MIT).
No upstream source bundled; core runtime dependencies unchanged.
Only the named synthetic scenario is validated, not a universal emulator.
