# Disposable Home Assistant virtual-device lab

This optional example combines the published FixtureKit alpha with
[HASS Test Data Creator](https://github.com/stacknoise/hass-test-data-creator)
v1.2.1 (Apache-2.0, copyright 2026 Anton Graichen-Hartl).
The original project supplies the device simulation and fault engine.
FixtureKit projects a small explicitly selected test-state representation.

Run only in a disposable test checkout, never against a production Home
Assistant instance. Python 3.14.2+ is required by this upstream version.
The original upstream test requirements select Home Assistant 2026.9.0.
FixtureKit uses its shared climate requirements instead (Home Assistant
2026.11.3 and the official pytest-homeassistant 2026.11.3).
The exact three selected upstream test imports are migrated in the
disposable checkout after revision and original-byte checks. See
[the supply-chain review](../../SUPPLY_CHAIN_REVIEW.md).

From the FixtureKit repository root, in a new Python 3.14 virtual environment:

    git clone --branch v1.2.1 --depth 1 https://github.com/stacknoise/hass-test-data-creator.git ha-lab-upstream
    git -C ha-lab-upstream rev-parse HEAD

Verify that the printed revision is
`a1576e495be9c84446c1b5864ce95d893f897c9e` before continuing.

    python -m pip install -r examples/scenario/requirements-lab.txt
    python examples/scenario/migrate_harness.py ha-lab-upstream
    cp examples/ha-lab/test_fixturekit_lab.py ha-lab-upstream/tests/
    cd ha-lab-upstream
    python -m pytest tests/engine/test_signals.py tests/devices/test_lifecycle.py tests/faults/test_faults.py tests/test_fixturekit_lab.py -q

The first-party bridge tests validate deterministic synthetic temperature
samples and create a virtual climate sensor inside the upstream pytest
Home Assistant test fixture. They inject an unavailable fault, advance the
test clock, check recovery, and remove the generated device and its entities.
No production instance, MQTT broker, physical device or external account
is needed. The frontend registration is mocked by upstream test fixtures.

Local results: 46 selected upstream cases and 2 FixtureKit bridge cases
passed on Python 3.14.7. This is a narrow native-entity interoperability
pilot, not a verified deployed UI, full protocol emulator, comprehensive
upstream audit or independent adoption. Do not use its state projection on
real household data without an appropriate policy and review.

No upstream source is bundled in FixtureKit. Only three test imports
in the disposable upstream checkout are changed. The example is
run beside the pinned upstream tests; upstream LICENSE and NOTICE remain
in that checkout. Core dependencies and Python support are unchanged.
