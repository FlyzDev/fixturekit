# FixtureKit Scenario Preview (source candidate)

Experimental standalone source bundle for synthetic climate and switch regression tests.
The historical P1 ZIP remains unchanged; its editor can close without warning
when applied steps have not been saved. Save before closing P1. The current
source candidate corrects that behavior.

Uses the published FixtureKit Core 0.1.0a10 unchanged. Python 3.12 is required;
Tk is optional for the editor. No Home Assistant, live hardware or network transport.

Extract the verified ZIP into a new trusted directory. From that directory, create
and activate a fresh Python 3.12 virtual environment (on Windows use `py -3.12`).
Install the exact hash-pinned packages from the public package index:

    python -m pip install --require-hashes --only-binary=:all: -r examples/scenario/requirements-offline.txt
    python -m pip check

After installation these commands run offline:

    python -m examples.scenario.offline_regression
    python -m examples.scenario.offline_regression --manifest examples/scenario/climate-timed.json
    python -m examples.scenario.offline_regression --manifest examples/scenario/switch-custom.json
    python -m unittest examples.scenario.test_offline_regression examples.scenario.test_editor -v

For a graphical desktop session with Tk:

    python -m examples.scenario.editor

Choose a device, add steps with separate response and expected-state fields, then
Run. Use Update to apply changes, or Reset fields to discard them. Save new never
overwrites existing files. New/Open/Close ask before discarding unsaved scenario changes or unapplied fields. Use only
reviewed synthetic manifests. Each scenario accepts 1–32 steps, optional integer
virtual advances up to 120000 ms per step and 600000 ms total. No real clock changes,
physical commands or arbitrary executable manifests. Exit 0 pass, 1 regression
failure, 2 invalid/execution error. Reports contain aggregate differences only.
This is not a device emulator, generic protocol engine or independent review.

The ZIP includes source and instructions, not Python, native libraries, wheels,
Home Assistant, the full Studio catalog or a self-contained offline installer.
Install requires package access. Programmatic Tk tests passed on macOS and
native Windows; Linux GUI, human UX and accessibility review remain open.

Project: https://github.com/FlyzDev/fixturekit
License: Apache-2.0 (see LICENSE). Optional dependencies are separately installed.
