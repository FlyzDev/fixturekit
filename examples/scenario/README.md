# Shared climate scenarios (experimental v1)

A first end-to-end interoperability pilot. One declarative JSON scenario
drives the disposable HASS Test Data Creator lab, FixtureKit projection,
VCR.py replay and DeepDiff verification. It does not implement arbitrary
commands, URLs, scripts, device adapters or a general scenario runner.

The version-1 contract supports two bundled scenario kinds. For climate-recovery, one native virtual climate sensor, one unavailable fault lasting
1–120 seconds, and recovery after advancing the fixture's clock. The
three states must be available, unavailable, available. Available states
must include a bounded numeric temperature; unavailable states omit it.
No extra fields are allowed. Numeric bounds are explicit; boolean numbers
are rejected. Manifest loading in the combined test uses FixtureKit's
bounded JSON reader. The clock duration applies to the HA lab; replay is
sequential rather than a real-time network simulation.

The climate-frozen scenario uses a custom virtual sensor with a changing
saw signal, a 60-second frozen-value fault, a midpoint observation, and
recovery after the fault expires. All three states remain available;
the first two readings must match and the third must change. The manifest
requires a duration of 30–120 seconds and a temperature range of at least 2 degrees.

## Lightweight offline regression (experimental)

If you only need to exercise the response-to-state boundary, the source-only
prototype reuses the same two scenario contracts, the shared replay frame
helper and the bounded DeepDiff adapter without installing Home Assistant.
Use Python 3.12 in a fresh virtual environment, from the repository root:

    python -m pip install --require-hashes --only-binary=:all: -r examples/scenario/requirements-offline.txt
    python -m examples.scenario.offline_regression
    python -m unittest examples.scenario.test_offline_regression -v

Select `--scenario climate-recovery` or `--scenario climate-frozen` to run
one case. Both scenarios use fixed synthetic values and an ordered in-memory
session double with no network transport. The report contains scenario names,
observation counts, fixed failure stages and counts-only structural differences.
The prototype detects stale availability during an outage and a reading that
stays frozen after recovery. Exit 0 means passed, 1 comparison failure, 2
execution or contract error. Installation requires package access; execution
requires no device, network service or Home Assistant installation.

### Define a reviewed synthetic device sequence

    python -m examples.scenario.offline_regression --manifest examples/scenario/climate-custom.json

The version-1 manifest accepts one to 32 sequential steps, each with an
independent `response` and `expected` object. Responses are either status
200 with a finite numeric `temperature` (-50 to 100), or status 503 with
no other fields. Expected states are `available` with temperature, or
`unavailable` without temperature. Unknown fields, versions and invalid
values are rejected. Responses and expectations need not agree: a mismatch
is a regression failure, not an invalid manifest. Climate requests use a fixed synthetic climate identity. No commands, URLs, imports, captures,
credentials or network calls can be specified by the manifest. Use only
reviewed synthetic files. Reports contain no input paths or values.
The bundled scenarios and their earlier manifest format are unchanged.

For a synthetic relay, set `"device": "switch"` at the manifest root
(climate remains the default). Status 200 requires integer `relay_state`
0 or 1, and status 503 must contain no payload fields. Expected states
are `off`, `on` or `unavailable`, without extra fields. The fixed switch
request identity differs from the climate identity. No write commands or
actual smart plug protocol are implemented.

    python -m examples.scenario.offline_regression --manifest examples/scenario/switch-custom.json

### Advance a deterministic virtual clock

    python -m examples.scenario.offline_regression --manifest examples/scenario/climate-timed.json

Each custom manifest step may optionally specify integer `advance_ms`,
from 0 to 120000, with a cumulative maximum of 600000 milliseconds.
The replay clock starts at zero and advances before each observation.
Trusted Python reader callbacks can inspect `session.monotonic_ms()`
to test freshness and cache-expiry logic. The sample advances through
0, 1000, 30000 and 31000 milliseconds without sleeping. Successful timed
runs report `virtual_elapsed_ms`; existing untimed reports stay unchanged.

This is a sequential regression example, not a real-time scheduler, actual device
parser acceptance, or a released Core command. The existing bundled HA manifest duration is
not simulated here. Virtual time does not change the host clock, simulate
network latency automatically or execute asynchronous tasks. The existing full HA lab remains separate. The optional
requirements reuse the reviewed comparison dependency hashes and published
Alpha 10 wheel, with no changes to the existing locks or Core dependencies.

## Experimental Studio scenario editor

With the optional offline requirements installed in Python 3.12 and Tk
available in a graphical desktop session, run from the source checkout:

    python -m examples.scenario.editor

Choose climate or switch before adding steps. Edit independent HTTP response
and expected-state fields, set virtual time advances, and use Add, Update,
Remove or Move to change the sequence. Open an existing reviewed manifest,
Save new to write a new JSON file (existing files are not overwritten), or
Run to display the counts-only regression result using the same in-memory
validation and execution path as the CLI. Save only reviewed synthetic data.
Apply edited fields using Add or Update before Run or Save. Reset fields
restores the selected step; selecting another step asks before discarding
unapplied fields. In the current source editor, New, Open and Close ask before discarding
unsaved scenario changes or unapplied fields. A failed Save new does not
mark the scenario saved. The historical published P1 editor does not protect
applied unsaved steps when closing; save before closing P1. This editor executes
only the fixed synthetic reader, not user Python code, live devices or the
HA lab. It is source-only; the historical Studio P1/P2 archives are unchanged.
Headless model tests do not establish cross-platform GUI usability.

For a minimal source bundle, see [source preview instructions](PORTABLE.md).
The historical [published P1 ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-scenario-preview-p1.zip) remains unchanged.
From a trusted source checkout, `python scripts/export_scenario_preview.py preview.zip`
creates a deterministic ZIP without overwriting an existing file. This is a
candidate export, not an additional PyPI version or an installer.

## Run the lab in one command

Use Linux or macOS for the pinned Home Assistant lab. Native Windows is
not supported by this dependency combination (Unix-only imports); use
the Studio consumer scope on native Windows instead. WSL has not been
verified.

With Git and [uv](https://docs.astral.sh/uv/) installed, run this from the
FixtureKit repository root:

    uv run --no-project --python 3.14 --with-requirements examples/scenario/requirements-lab.txt python examples/scenario/run_lab.py

List bundled scenarios with `python3 examples/scenario/run_lab.py --list`.
To run both and save their combined dashboard, use the
[Studio execution entry point](../studio/README.md#run-studio).

Select the frozen sensor scenario by appending `--scenario climate-frozen`
to the command above. The default remains climate-recovery.

The runner checks the expected Python and dependency versions, validates the
contract, clones and verifies the exact upstream revision in a temporary
directory, runs the combined scenario, and prints a versioned JSON summary.
Temporary source and JUnit files are removed when the run finishes. The first
run needs internet access for dependency installation and upstream checkout;
the replay itself is offline. No existing Home Assistant installation is used.

Exit codes: 0 passed, 1 test failure/skip, 2 execution or report error.
Reports include fixed stage names and test counts, not raw captures, paths
or exception output. A missing, truncated or skipped test result does not
count as a pass. To investigate a failure, use the manual steps below.
The scenario harness uses the official pytest-homeassistant 2026.11.3,
Home Assistant 2026.11.3 and its Pillow 13.0.0 dependency. The pinned
upstream test checkout receives only three verified import namespace
updates before execution; no simulation code or assertions are changed.
See [supply-chain review](../../SUPPLY_CHAIN_REVIEW.md) for audit evidence.
Use only disposable synthetic environments.
The direct dependencies are pinned; the full transitive environment is
not yet locked across platforms. This runs only the two bundled synthetic scenarios, not arbitrary
user-provided scenario commands.

## Manual reproduction

Use Python 3.14.2+ and a disposable checkout, following the
[HA lab instructions](../ha-lab/README.md). Verify upstream revision
`a1576e495be9c84446c1b5864ce95d893f897c9e`.

From the FixtureKit repository root, with that virtual environment active:

    python -m pip install -r examples/scenario/requirements-lab.txt
    python -m unittest discover -s examples/scenario -p 'test_*contract.py' -v
    python examples/scenario/migrate_harness.py ha-lab-upstream
    mkdir -p ha-lab-upstream/tests/fixturekit_scenario
    touch ha-lab-upstream/tests/fixturekit_scenario/__init__.py
    cp examples/scenario/scenario_contract.py examples/scenario/climate-recovery.json examples/scenario/climate-frozen.json examples/scenario/test_combined_scenario.py ha-lab-upstream/tests/fixturekit_scenario/
    cp examples/diff/compare.py ha-lab-upstream/tests/fixturekit_scenario/
    cd ha-lab-upstream
    python -m pytest tests/fixturekit_scenario -q

The combined test checks device/entity cleanup, replay ordering, cassette
immutability and exact timeline equality using the same bounded, counts-only
[comparison adapter](../diff/README.md) as the standalone example. The
unavailable fault removes the temperature field and changes the status;
the frozen fault leaves the reading unchanged until recovery. It uses a reserved synthetic
endpoint, disables recording and mocks normal socket-connect/DNS paths.
This is not a general network sandbox. Do not use real account data or
a production Home Assistant instance.

Upstream engines are used via their public APIs and test fixtures:
[HASS Test Data Creator](https://github.com/stacknoise/hass-test-data-creator)
(Apache-2.0; copyright 2026 Anton Graichen-Hartl),
[VCR.py](https://github.com/kevin1024/vcrpy) (MIT),
[DeepDiff](https://github.com/qlustered/deepdiff) (MIT).
No upstream source bundled; core runtime dependencies unchanged.
Only the two named synthetic scenarios are validated, not a universal emulator.

The runner ignores ambient PYTEST_* variables when invoking pytest
for the fixed contract and integration tests. Contract plugin autoload
is explicitly disabled; integration retains the pinned harness's plugin
discovery. This protects catalog consistency, not execution isolation.

### Opt-in step diagnostics (source checkout only)

    python -m examples.scenario.step_diagnostics --manifest examples/scenario/climate-timed.json

This separate experimental command reports 1-based step indices, virtual
elapsed milliseconds, pass/fail/error/not-run states, and fixed reason codes.
A mismatch in the fourth expectation produces `step: 4`, `elapsed_ms: 31000`,
`reason: expectation-mismatch`, and category counts. Later steps are marked
not-run if replay or comparison cannot continue. It checks that the trusted
reader consumes exactly one frame per step. Reports omit raw snapshots,
values, arbitrary exception text and input paths. Exit codes remain 0/1/2.
This is not yet integrated into the graphical editor or Studio viewer and
is not included in the immutable published P2 ZIP. Use the existing
hash-pinned offline dependencies and reviewed synthetic manifests only.
