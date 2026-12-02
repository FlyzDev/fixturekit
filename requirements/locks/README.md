# Experimental dependency locks

The original four universal requirements exports were produced with uv 0.13.12
on 2026-12-02 from the existing direct pins. Only the listed Python minors
are in scope. All installs require SHA-256 hashes and binary wheels;
no source builds are permitted by the locked audit workflow.
The Alpha 9 migration replaces only the FixtureKit version and its two
verified public distribution hashes; all other versions and hashes remain fixed.
Fresh hosted acceptance is required.

| Lock | Python | Input |
| --- | --- | --- |
| network-chaos.txt | 3.12 | iot-fixturekit==0.1.0a9 |
| replay.txt | 3.12 | examples/replay/requirements.txt |
| kasa-energy.txt | 3.13 | examples/diff/requirements.txt + python-kasa==0.13.0 |
| kasa-network.txt | 3.12 | iot-fixturekit==0.1.0a9 + python-kasa==0.13.0 |

From the repository root with the selected Python minor, uv 0.13.12
and pip-audit 2.10.1 installed in a trusted tooling environment:

    python scripts/audit_dependency_lock.py replay --output-dir replay-audit

The script creates a disposable environment, installs with hash and
wheel checks, inventories actual distributions and rejects incomplete,
skipped or mismatched scans. It fails if advisories are found. The output
directory must be new. Scans need network access to the advisory service;
an outage is not a successful audit.

To propose a refreshed lock in a scratch directory, use these commands
(POSIX shell):

    D=$(mktemp -d)
    cp examples/replay/requirements.txt "$D/replay.in"
    cp examples/diff/requirements.txt "$D/kasa-energy.in"
    printf 'python-kasa==0.13.0\n' >> "$D/kasa-energy.in"
    printf 'iot-fixturekit==0.1.0a9\npython-kasa==0.13.0\n' > "$D/kasa-network.in"
    printf 'iot-fixturekit==0.1.0a9\n' > "$D/network-chaos.in"
    uv pip compile "$D/network-chaos.in" --python-version 3.12 --universal --generate-hashes --no-header --no-annotate -o "$D/network-chaos.txt"
    uv pip compile "$D/replay.in" --python-version 3.12 --universal --generate-hashes --no-header --no-annotate -o "$D/replay.txt"
    uv pip compile "$D/kasa-energy.in" --python-version 3.13 --universal --generate-hashes --no-header --no-annotate -o "$D/kasa-energy.txt"
    uv pip compile "$D/kasa-network.in" --python-version 3.12 --universal --generate-hashes --no-header --no-annotate -o "$D/kasa-network.txt"

Review differences, run the locked audit and relevant tests before
accepting new bytes. Recompilation against the live index may select
new versions; installation from an accepted lock fixes versions/hashes,
not the availability of those files or safety of their code.

Local macOS ARM64 hash-checked installs and audits passed. Hosted Linux, Windows and macOS checks passed all six jobs
(run 46871647919). The standalone
Replay, Kasa Energy and initial Network Chaos CI installs use these locks.
The unified Studio runner uses the Kasa Energy, Kasa Network and HTTP
Network locks. The Linux/macOS CLI defaults to separate HA candidate
locks for Climate, HA Network and Cosa, with two verified local source
builds. Windows consumers use direct HA pins. The historical Pillow
blocker has been remediated; the candidate locks are not ordinary
portable wheel-only locks.
The audit tooling's own transitive dependencies were not locked at this historical checkpoint; see the audit-tools section below.

## Experimental source-build pilot

habluetooth-build.txt is a separate three-package build-tool lock,
not an HA runtime lock. Obtain the exact habluetooth 7.2.2 source
archive from PyPI, then run with Python 3.14.2+ (3.14 series),
uv 0.13.12 and trusted native compiler/SDK:

    python scripts/test_build_habluetooth_wheel.py
    python scripts/build_habluetooth_wheel.py /path/to/habluetooth-7.2.2.tar.gz --output-dir candidate-wheel

The script verifies the source filename, size and fixed SHA-256,
creates a disposable build environment, installs hash-locked wheels,
builds with uv offline mode and records a candidate wheel hash.
It does not isolate the build backend from the operating system,
lock the compiler or guarantee reproducibility. The output is not
a signed attestation or an accepted runtime dependency. Do not
publish it or replace a runtime lock with it without further review.
PyRIC 0.1.6.3 is also source-only. A separate fixed-archive builder
reuses the three hash-locked build tools:

    python scripts/test_build_pyric_wheel.py
    python scripts/build_pyric_wheel.py /path/to/PyRIC-0.1.6.3.tar.gz --output-dir pyric-candidate

PyRIC uses a fixed SOURCE_DATE_EPOCH to avoid ZIP timestamp drift.
Two local builds matched; both earlier candidate wheels enabled
successful scratch HA installations. The final timestamp-normalized PyRIC wheel also passed both scratch HA
environment installations, advisory scans and runtime checks on macOS ARM64.
The candidate input locks now reside in requirements/candidates, separately
from accepted runtime locks. Run the experimental probe with Python 3.14.2+
within 3.14, uv 0.13.12 and trusted build tools:

    python scripts/probe_ha_wheels.py --output-dir ha-probe

This downloads only the two fixed, verified source archives, builds local
candidate wheels and replaces exactly their two source hashes in scratch
locks. The Linux/macOS CI probe installs those scratch locks with wheel-only
hash checks and audits/tests the result. It uploads only reports/manifests,
not wheels. Hosted acceptance, cross-platform provenance and PyRIC license
review remain open. No production use or redistribution is authorized.

The standalone locked audit and experimental source-wheel builders use
the same child environment policy as unified Studio: ambient Python,
uv and pip overrides are removed, Python user-site packages and uv
configuration discovery are disabled. The parent interpreter and host
PATH, Git, proxy/TLS, compiler and remaining OS configuration must
still be trusted. This does not isolate credentials or sandbox builds.

## Climate candidate (checkpoint 166)

The historical Pillow 12.3.0 gate was remediated by the official
pytest-homeassistant 2026.11.3 harness. The new universal
requirements/candidates/climate.txt is generated from
examples/scenario/requirements-lab.txt with uv 0.13.12,
--python-version 3.14.2 --universal --generate-hashes --no-header
--no-annotate --no-emit-index-url. It shares the two verified source
builds with the HA/Cosa candidates. The probe writes three scratch
locks, each with only those source hashes replaced by local wheel
digests. macOS wheel-only hash installation, 129-package audit
and both Climate scenarios passed. Linux/macOS hosted candidate acceptance subsequently passed, including
47/47 extended checks on each OS. The CLI defaults to candidate mode
on those platforms; new default-routing CI is pending.

## Audit-tool bootstrap (checkpoint 186)

audit-tools.in and audit-tools.txt pin uv 0.13.12, pip-audit 2.10.1
and their transitive dependencies using uv universal resolution for
Python 3.12+ and SHA-256 hashes. The tested interpreter series are
3.12, 3.13 and 3.14. The lock is separate from runtime and native
build locks.

    python scripts/install_audit_tools.py --output-dir audit-tools

With a trusted Python and pip bootstrap, this creates a fresh venv,
installs hash-required wheels, records the complete installed
inventory and requires an exact-coverage zero-finding advisory scan
before exposing the tool environment. Existing output is rejected.
On GitHub Actions, --github-path adds its bin/Scripts directory to
subsequent steps only after the gate passes. The dependency-lock,
HA wheel-probe and TP-Link research workflows use this bootstrap
and retain inventory/advisory evidence separately, not the venv.
Local macOS wheel-only installs and scans passed on all three
Python series (30/29/29 packages); actual pip bootstrap on 3.12
also passed. Hosted migration acceptance pending. The initial
interpreter, pip bootstrap, native compiler, audit service and
other release/test tool environments are not covered by this lock.
A self-audit is not independent security attestation.

## Release verification tooling (checkpoint 187)

The release-build and release-test locks separately pin the build/Twine
toolchain and pytest/pre-commit runner, including their transitive
dependencies, with universal Python 3.12 resolution and hashes.
The manual read-only release-check workflow installs and audits these
environments before building. The newly built wheel is installed
without dependency resolution. The genuine pre-commit consumer hook
still creates its own environment; its internal bootstrap is not
covered by the release-test lock. The separate publishing workflow
and previously published Alpha 8 bytes are unchanged.
Local macOS Python 3.12: build inventory 26, test inventory 15,
zero known findings; distribution checks, 197 Core, 19 installed
integration and four genuine pre-commit checks passed.
Hosted release verification pending.

Checkpoint 188: hosted release check 46898646001 passed with
30/31/15 audited tool distributions and zero known findings.
Downloaded verification artifact hashes and exact source revision
matched. Audit-tool migration passed the 8-job dependency matrix
and 2-job TP-Link research matrix. The three tool locks now have
an exact direct-input drift gate before environment setup; the
lock contents remain unchanged.

Checkpoint 190: the manual Unified Studio platform matrix also
uses the common hash-locked audit-tool installer and retains its
tool inventory separately. The catalog and runtime dependency
policies are unchanged. Local preflight passed with audited
Python 3.13 tooling; hosted acceptance pending.
