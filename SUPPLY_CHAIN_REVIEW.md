# Supply-chain review — 2026-12-02

First-party source review; not an independent audit or an assertion that
all code paths are secure. Published Alpha 7 remains immutable.

## Workflow controls

All 47 direct external Action references in 12 checked-in workflows were
resolved from their upstream v4/v5 tags or release/v1 branch and pinned to
the full commit SHA. The setup-uv annotated tag was peeled to its commit.
This does not authenticate upstream authors or pin nested actions, container
images, hosted runner contents or downloaded Python dependencies.
The network job now selects the same uv 0.12.17 as the unified runner;
that version is a reproducibility pin, not a security endorsement.

The repository reports read-only default workflow permissions and cannot
approve pull requests via Actions. All checked-in workflows declare
contents: read. Only the manual PyPI publish job receives id-token: write,
after the verification job, in the pypi environment. The environment has
required review and custom branch restrictions; self-review is allowed,
so this is not independent two-person approval. No publication was invoked.

The repository-only policy checker and its ten negative cases run in
the existing Linux CI YAML-validation step. It rejects moving Action
references, excessive permissions, persisted checkout credentials,
pull_request_target and removed publication guards. This is a narrow
repository policy check, not a general workflow security analyzer.

## Optional dependency advisory scan — OPEN

A fresh resolved Python 3.13 macOS environment for the optional
ha-network experiment was inventoried using importlib.metadata.
It selected Home Assistant 2025.12.5, python-kasa 0.13.0 and
iot-fixturekit 0.1.0a7, with 134 installed distributions in total.
pip-audit queried the package advisory service using that exact
inventory (--disable-pip --no-deps). It returned exit 1, 228 advisory
entries across 11 distributions, representing 154 distinct package/ID
pairs after removing exact duplicate IDs per package. Aliases may
still describe the same underlying issue; these are not 154 proven
exploitable vulnerabilities in FixtureKit.

| Distribution | Observed version |
| --- | --- |
| aiohttp | 3.13.2 |
| cryptography | 46.0.2 |
| homeassistant | 2025.12.5 |
| litellm | 1.95.0 |
| orjson | 3.11.3 |
| pillow | 12.0.0 |
| pyjwt | 2.10.1 |
| pyopenssl | 25.3.0 |
| requests | 2.32.5 |
| uv | 0.9.6 (dependency inside the audited environment, not host runner) |
| zeroconf | 0.148.0 |

Reproduce the inventory in a disposable environment (resolution may vary
by date and platform):

    uv run --no-project --python 3.13 --with homeassistant==2025.12.5 --with python-kasa==0.13.0 --with iot-fixturekit==0.1.0a7 python -c 'import importlib.metadata as m; print("\n".join(sorted(d.metadata["Name"]+"=="+d.version for d in m.distributions())))' > ha-network-inventory.txt
    uv run --no-project --python 3.12 --with pip-audit python -m pip_audit --disable-pip --no-deps -r ha-network-inventory.txt

The published Core has no required runtime dependencies. This inventory
is not an audit of every Core, CI, optional Studio or upstream dependency,
and no exploitability assessment was performed. Do not expose the
historical Home Assistant test environment to untrusted networks,
real credentials or production installations. Use only disposable,
trusted, synthetic loopback experiments.

Next: evaluate a newer compatible Home Assistant/Python/Kasa environment
in isolation, compare advisory inventories and rerun coordinator and
consumer acceptance tests before changing the historical pins. Audit the
climate and replay environments separately; review host uv and build
tools, then consider platform-specific locks and hash verification.
Do not mark the beta dependency gate passed merely because CI passes.

## Home Assistant upgrade acceptance

The earlier findings above describe the historical 2025.12.5 environment.
On 2026-12-02, PyPI listed Home Assistant 2026.11.3 (Python >=3.14.2).
The Cosa and HA-network runners now select that version with Python 3.14;
python-kasa remains 0.13.0. The isolated scheduled entity test initializes
ConfigEntries and the device registry before loading the entity registry.

The fresh macOS ARM64 Python 3.14.7 inventories were scanned with
pip-audit 2.10.1, --disable-pip --no-deps:

| Environment | Distributions | Packages with reported advisories | Exit |
| --- | ---: | ---: | ---: |
| HA-network | 109 | 0 | 0 |
| Cosa | 110 | 0 | 0 |

The HA-network three-case test and Cosa's 19 unit tests and 12-case
matrix passed locally. The previous SHA-pinning changes passed all eight
triggered hosted workflows. No publication workflow was invoked.
These scans are point-in-time results, not proof of absence of defects.
The climate, replay, Kasa-only, Go proxy, build tools, host uv and other
transitive dependency inventories remain open. Existing historical demo
files are preserved and do not attest to the new environment.

The complete upgraded extended catalog passed 47/47 in one local execution
(48.81 seconds including command setup); all eight collection files
verified with the offline integrity command. Hosted upgrade acceptance
remains open.

## Remaining Python inventories

On 2026-12-02, pip-audit 2.10.1 scanned the following resolved macOS
ARM64 environments, using exact installed versions and --no-deps:

| Environment | Distributions | Packages with advisories | Distinct package/ID pairs |
| --- | ---: | ---: | ---: |
| Replay (Python 3.12) | 15 | 0 | 0 |
| Kasa Energy (Python 3.13) | 21 | 0 | 0 |
| Kasa Network (Python 3.12) | 18 | 0 | 0 |
| Build/test tools with uv 0.12.17 (Python 3.12) | 41 | 1 | 2 |
| Climate (Python 3.14) | 145 | 5 | 78 |

Climate initially failed inventory ingestion because two pip versions
were visible (26.3 and interpreter-base 26.2.1). The retry retained
the active importlib.metadata version, 26.3. The five flagged packages
were PyJWT 2.13.0, aiohttp 3.14.3, cryptography 48.0.1, Pillow 12.3.0
and uv 0.12.5. The climate harness pins Home Assistant 2026.9.0 via
pytest-homeassistant-custom-component 0.13.363. PyPI's newer
0.13.375 harness pins Home Assistant 2026.10.4; compatibility and
advisories require separate validation before switching.

The build/test tools scan reported two advisory IDs for uv 0.12.17.
The isolated candidate uv 0.13.12 returned no known advisories; both
CI runner pins were updated. The host's existing uv was not replaced.
This does not update the independent uv dependency inside Home Assistant.

The Go proxy binary inventory was inspected with go version -m
(Go 1.27.1, pinned Toxiproxy source ff428b0e2c46af894c55711c2a3e427fce6b1ef2,
15 module dependencies). Go advisory scanning remains open.
Python scans are point-in-time observations, not complete lockfile
or exploitability assessment. The climate dependency gate remains OPEN.

## Climate harness upgrade

The latest stable pytest-homeassistant-custom-component 0.13.375
resolved with Home Assistant 2026.10.4. The candidate inventory
contained 160 distributions (active metadata versions); pip-audit
2.10.1 reported 42 distinct advisory IDs in one distribution, Pillow
12.3.0, and no skipped packages. Compared to the previous 145-package
inventory, four of the five previously flagged package names no
longer had reported findings. These counts are not exploitability or
severity measurements.

Home Assistant 2026.10.4 declares Pillow==12.3.0. Adding Pillow==13.0.0
to the requirements failed normal uv resolution. No dependency override,
forced install or advisory suppression was used. The improved compatible
harness is selected by the shared climate runner and its version gate;
the remaining Pillow findings are an open beta dependency gate.
The standalone historical upstream HA lab still uses upstream's own
requirements; its environment is not remediated by this change.

Local macOS checks passed: both climate scenarios (12/12), three
collection file integrity checks, 14 runner regressions and 103 Studio
regressions. The previous HA-network/Cosa upgrade passed all seven
triggered hosted workflows. Hosted acceptance of this climate change
remains open. Go advisory scanning and full environment locks remain open.

## Go proxy and standalone HA lab follow-up

PyPI still lists pytest-homeassistant-custom-component 0.13.375 as
the newest release (2026-10-25). It requires HA 2026.10.4, whereas HA
2026.11.3 requires Pillow 13.0.0. No compatible released harness was
found for that newer HA pin; no dependency override was attempted.

The standalone upstream HA lab was exercised with the shared climate
requirements, preserving upstream source revision a1576e495be9c84446c1b5864ce95d893f897c9e.
All 48 selected tests passed. CI and reproduction instructions now use
the same environment as the climate runner. Pillow remains an open
dependency advisory gate in both experiments.

govulncheck v1.10.0 binary mode scanned the pinned Toxiproxy v2.13.0
binary built with Go 1.27.1 on macOS ARM64. Exit 3, nine standard
library symbol-level findings, three additional package findings and
two additional module findings. The same clean source revision was
rebuilt separately with Go 1.27.4, without modifying the original
binary or system Go installation. The replacement binary scan returned
exit 0, no known vulnerabilities found. CI selects Go 1.27.4 and
runs the pinned scanner before executing the proxy. Binary analysis
does not establish absence of vulnerabilities or exploitability.

Rebuilt Go 1.27.4 proxy passed the 10 network and report tests and
three Home Assistant coordinator tests locally.

## Hash-locked environment pilot

Three universal, version- and SHA-256-pinned requirements exports were
generated with uv 0.13.12 and accepted after fresh macOS ARM64 wheel-only
installs. Replay (14 installed distributions), Kasa Energy (20) and Kasa
Network (17) had no known advisories or skipped packages in the locked
inventories. The Alpha 7 hashes match the immutable published wheel and
sdist. Replay 2/2, Kasa Energy 18/18 and Network Chaos 10/10 tests passed
in those environments.

The new dependency-locks workflow checks locked installations and exact
advisory coverage across six platform/environment jobs. Incomplete,
skipped or mismatched inventories and reported advisories fail the audit.
The existing standalone Replay, Kasa Energy and initial Network Chaos
CI installs also select the corresponding hash-locked wheel sets.
Reproduction and refresh instructions are in requirements/locks/README.md.

HA Network and Cosa universal candidate locks initially needed a minimum
Python of 3.14.2 rather than 3.14. Their wheel-only macOS installation
then failed because habluetooth 7.2.2 had no usable wheel. These candidates
were not committed or forced to build from source. Shared climate's
Pillow finding, HA wheel/source-build provenance, audit tooling transitive
locks, unified Studio locked execution and hosted lock acceptance remain
open. The locked audit requires the advisory service; failure is not a
clean result.

## Unified locked Kasa execution

All six hosted dependency-lock audit jobs passed (46871647919).
The unified runner now creates a disposable uv venv for Kasa Energy
and Kasa Network, synchronizes the respective lock with required hashes
and wheel-only installation, and executes the resulting interpreter.
A missing lock fails preflight; an environment or installation failure
is a fixed incomplete-report reason, never an unlocked fallback.
Four new orchestration regressions cover these boundaries (107 local
Studio tests passed). Other report scopes remain outside the locked
execution path. No change to the published Core or recorded demos.

Direct execution through the new locked setup passed Kasa Energy 12/12
and Kasa Network 5/5 locally with uv 0.13.12 and rebuilt Go proxy.

## HA source-build provenance pilot

The previous combined run with locked Kasa reports completed locally:
47/47 checks, all eight collection files verified (197.57 seconds).
The prior hosted network runs 46871647580 and 46871000864 and lock
audit run 46872162066 completed successfully.

PyPI lists only habluetooth-7.2.2.tar.gz for version 7.2.2, not a
wheel on any platform. The 132789-byte archive matches SHA-256
0ac541654962044c0d2ebb7a97c14675eb50db8a0c0cf9f8e253e9cd36bebb52
in both candidate HA locks. Its pyproject build requirements resolve to
Cython 3.3.2, poetry-core 2.5.0 and setuptools 84.2.1; their hash-locked
wheel-only build environment scanned clean (three distributions).

The fixed archive was built with Python 3.14.7 and uv 0.13.12 on
macOS ARM64, using no build isolation and uv offline mode inside a
separately provisioned disposable environment. A local native wheel
was generated with SHA-256
e37b8286126448ba91b9f0b46193721fec372598dcc4a7fa7d106f3b8ae8b255.
The candidate wheel is not published or included in the repository.
A narrow source verification/build script and build-dependency lock
are provided for local reproduction experiments, not production use.
Offline uv flags do not sandbox the upstream build backend; compiler,
SDK, interpreter and operating-system provenance and deterministic
output are not established.

Replacing the source hash with the local wheel hash in scratch HA
Network and Cosa locks exposed a second source-only package:
PyRIC 0.1.6.3 (PyPI sdist SHA-256
b539b01cafebd2406c00097f94525ea0f8ecd1dd92f7731f43eac0ef16c2ccc9).
Both wheel-only installs failed; neither HA runtime lock is accepted.
Do not relax the wheel-only runtime policy or publish these local
binary artifacts. Further source/build dependency inventory, compiler
provenance, cross-platform acceptance and Pillow remain open.

The checked-in pilot script repeated the local build and emitted the same
wheel SHA-256 in a second scratch directory; two source-integrity tests
and 107 Studio tests passed. This is a same-host observation, not
cross-host reproducibility or signed provenance.

## PyRIC source-build and full HA installation pilot

A fresh PyPI release-file inventory checked 124 unique package/version
pairs in both universal HA candidate locks. All requests succeeded.
Only habluetooth 7.2.2 and PyRIC 0.1.6.3 had no published non-yanked
wheel; the other 122 pairs had at least one wheel (not proof of
compatibility with every platform). Verified the 870401-byte PyRIC
source archive against the previously recorded SHA-256 and built it
with the same three locked build tools. Both scratch HA candidate
locks were updated with the two locally produced wheel hashes;
fresh wheel-only, hash-required installs succeeded on macOS ARM64
Python 3.14.7. pip-audit reported no advisories and no skipped packages
in HA Network (108 distributions) or Cosa (109 distributions).
HA coordinator 3/3, Cosa 19/19 unit tests and 12/12 compatibility cases
passed in those exact scratch installations.

PyRIC's first two candidate builds had identical contents in all 31 ZIP
members, but different timestamps and whole-wheel hashes. The checked-in
PyRIC builder now sets SOURCE_DATE_EPOCH=1704067200. Two fresh builds
with separate temporary environments and directories produced the same
SHA-256 8516af040907ee3a49b3edc835ba8304124904a4fc3bbe739c979b26f6ccff20.
The installation tests above used the earlier candidate wheel, not this
final timestamp-normalized artifact. No binary or runtime lock has been
published. Same-host repeatability does not establish compiler or OS
provenance, cross-host reproducibility or a sandbox. PyRIC source
includes GPLv3 licensing; redistribution has not been approved.
All eight hosted workflows from ab42975 completed successfully.

## Final local candidate acceptance and platform probe

The timestamp-normalized PyRIC wheel (SHA-256 8516af040907ee3a49b3edc835ba8304124904a4fc3bbe739c979b26f6ccff20)
was installed in both fresh HA candidate environments with the verified
habluetooth wheel and required hashes, wheel-only installation. Both
point-in-time audits returned no known advisories, no skipped packages
(108 HA Network and 109 Cosa distributions). HA coordinator 3/3, Cosa
19/19 unit tests and 12/12 compatibility cases passed.

Candidate requirements are stored separately under requirements/candidates.
The fixed-source probe downloads only the reviewed archives, verifies
size and digest, builds in disposable locked environments, and substitutes
the two source digests with locally observed wheel digests. A Linux/macOS
GitHub Actions pilot checks installation, exact advisory coverage, proxy
binary scan and actual integration tests. Only manifests, inventories,
advisory results and the Cosa report are uploaded; binaries are not.
This is not a sandbox, signed attestation or accepted portable runtime
lock. Hosted results, compiler/OS provenance, PyRIC license review,
Climate Pillow and independent security review remain open.

The complete local source-fetch/build/lock-substitution probe passed; both generated scratch locks matched the final runtime-tested lock bytes exactly.

## Platform acceptance evidence

The first Linux/macOS candidate run (46873792246) passed source builds
and hash-required runtime installs/advisory scans on both platforms;
integration acceptance was still running at the time of inspection.
Do not promote the candidate runtime locks until final hosted results
and retained evidence are checked. The probe now records a separate
unsigned toolchain evidence JSON: checkout revision, OS release,
architecture, Python version/ABI, uv version, compiler version and
macOS SDK version, SHA-256 of seven fixed inputs and three outputs.
These are observations from trusted local tools, not cryptographic
attestations or a locked compiler/OS image. A local dirty checkout's
revision alone is not proof of source identity; input hashes identify
the actual selected files. No binary upload or publication is enabled.

Source archive license review confirmed Apache-2.0 for habluetooth
and GPLv3-or-later language in PyRIC's LICENSE, alongside additional
redistribution text. No redistribution decision or legal compatibility
determination is made here; local builds remain experimental.
Independent review issues #1 and #2 are open with zero comments.
Pillow and native Windows HA candidate acceptance remain open.

The local evidence-enabled probe completed successfully with Python 3.14.7,
Apple clang 21.0.0, SDK 26.4 and uv 0.13.12. Linux candidate job completed
successfully in run 46873792246; macOS integration was still running.
Two evidence tests and 107 Studio regressions passed.

## Opt-in candidate Studio execution

Hosted run 46873792246 completed successfully on Linux and macOS.
Downloaded evidence was rechecked locally: Linux HA Network 106 and
Cosa 107 distributions, macOS 108 and 109, complete coverage and no
reported advisories; both Cosa report matrices 12/12. PyRIC wheel
SHA-256 matched across both hosted platforms and the local build.
Native habluetooth wheel hashes differed between platforms and
between the hosted and local macOS environments. No claim of
cross-host native reproducibility is made.

The Studio runner now offers explicit --ha-candidate for Cosa and
HA Network on Linux/macOS. It builds the verified source-only
dependencies in temporary directories, requires wheel hashes and
uses the resulting interpreter without an unlocked fallback. Default
behavior is unchanged. Execution summary identifies the option;
collection schemas remain unchanged. The experimental build path is
not a fresh advisory scan or independent attestation. Climate and
native Windows HA candidate execution remain outside this option.

The new CLI passed the local ha-network scope (3/3, two collection files)
and consumers scope (24/24, three collection files), with the opt-in mode
recorded in both execution summaries. Four new orchestration regressions
passed (111 total Studio tests). Hosted opt-in verification is configured.

## Minimal HTTP network lock

The HTTP network report requires only the dependency-free released
FixtureKit alpha 7 wheel. Its separate requirements lock contains the
same published artifact hashes as the existing accepted locks. The
unified runner now installs it in a fresh hash-required wheel-only
environment and executes the prepared interpreter. The local real
proxy scope passed 3/3, two collection files verified, and its
single-package advisory inventory was clean. Two Linux/macOS lock
audit jobs were added (eight total). Studio 111/111 and audit script
4/4 regressions passed. Hosted toolchain-evidence run 46874216691
completed successfully; the newer opt-in run remains pending.

## Official Climate test harness — checkpoint 164

The preceding 0.13.375/Pillow 12.3.0 findings are historical.
Home Assistant now distributes its own pytest-homeassistant package:
https://pypi.org/project/pytest-homeassistant/2026.11.3/ .
Its metadata pins Home Assistant 2026.11.3, whose dependency is
Pillow 13.0.0. Normal dependency resolution succeeded on macOS
Python 3.14.7 with Alpha 8, without overriding a dependency.
The public Alpha 8 wheel was supplied from its previously verified
download because the older local uv index view was stale.

The original upstream lab release remains v1.2.1 at
a1576e495be9c84446c1b5864ce95d893f897c9e. The fixed migration helper
checks the revision and SHA-256 of three selected test files before
changing their single legacy import namespace. No upstream simulation
code or assertions change. FixtureKit's own bridge import is updated.
Both the standalone 48-case lab and two combined integration cases
passed with only those three upstream import changes. The two
structured climate runs also passed 12/12 using a local clone of
the exact upstream revision. Only the clone source was substituted
in the local structured-run trial; tests and version checks were real.

Complete installed inventory audit (pip-audit 2.10.1): 129 packages,
zero affected and no skipped entries. This is point-in-time evidence,
not a guarantee of safety or an all-platform lock. Shared Climate CI
now requires a fresh inventory audit, verifies its coverage and
retains audit evidence before scenario execution. Hosted acceptance
is pending; the prior Pillow gate is remediated locally but not
closed until the new hosted checks pass.

## Official Climate hosted acceptance — checkpoint 165

At d3ea1f8, shared scenario run 46884849518 and standalone lab
46884849507 passed. Downloaded Linux audit inventory contained 127
packages, including HA and pytest-homeassistant 2026.11.3, Pillow
13.0.0 and FixtureKit 0.1.0a8. Exact advisory coverage for that
inventory: zero affected, no skipped entries. Local macOS 129
package result remained zero affected. This closes the historical
Pillow 12.3.0 compatibility/advisory blocker for the tested
Climate dependency set. It is not a full environment lock.

The hosted audit used pip freeze, which omits bootstrap pip.
For future runs the audit enumerates actual installed metadata
via the existing inventory helper, including bootstrap packages.
A local comparison against the 129-package advisory report passed
exactly. The revised hosted inventory collection awaits fresh CI.

## Climate hash-lock candidate — checkpoint 166

uv 0.13.12 produced requirements/candidates/climate.txt from the
official harness requirements, targeting Python 3.14.2 with universal
resolution and SHA-256 hashes. Public PyPI metadata was checked for
all 142 distinct pinned name/version pairs; 140 offered wheels and
two were source-only (habluetooth 7.2.2 and PyRIC 0.1.6.3).
The existing fixed-source, locally built wheel mechanism applies.
A scratch lock with exactly those two source digests replaced by
verified local wheel hashes installed with required hashes and
wheel-only mode on macOS 3.14.7. Complete 129-package audit found
zero affected distributions; both structured scenarios passed 12/12
using a local clone of the pinned upstream revision. A fresh probe
rebuilding the two wheels produced the identical scratch Climate
lock bytes. No wheels are redistributed.

The experimental Linux/macOS HA wheel CI now installs, audits and
exercises the Climate candidate as well, retaining evidence and
both scenario reports. Default Studio Climate still uses direct
pins; adoption of the candidate path awaits hosted validation.
Compiler/SDK reproducibility, tooling locks and independent review
are not resolved by this candidate.

## Climate candidate execution — checkpoint 167

At 07675d1, hosted Linux candidate install and complete 127-package
advisory audit passed (zero known findings), but the subsequent
structured Climate execution returned error. The macOS Climate
step passed. The failing workflow did not retain its scenario JSON
because the copy followed a failing command. The exact failure
stage is unknown. CI now retains fixed structured reports even
when the scenario fails and attempts the existing counts-only
diagnostic, preserving the original nonzero exit. The additional
opt-in Studio Climate step is required when that prior step passes.

The experimental --ha-candidate flag now accepts both Climate
identities, maps them to the shared climate.txt candidate lock,
and executes the prepared interpreter directly. No unlocked fallback
is allowed. Default execution is unchanged. The local real macOS
opt-in execution passed both scenarios (12/12), collection integrity
3/3, and 120 Studio regressions. Both source builds and runtime
environments were created per report. Hosted acceptance remains
pending; this does not close the locked Climate gate.
