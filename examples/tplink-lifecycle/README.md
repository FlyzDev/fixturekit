# Research-only built-in TP-Link switch lifecycle pilot

This isolated synthetic experiment is not in the accepted Studio catalog
or default CI. The historical default research mode uses pre-release Home
Assistant and official pytest-homeassistant 2026.12.0b6. Explicit
--stable mode uses 2026.12.0 and FixtureKit Alpha 9. Both use the exact
bundled TP-Link pin python-kasa[speedups]==0.13.0, PyAV 19.0.2 and Pillow
13.0.0. It explicitly rejects the historical affected stable environment.
The stable Studio environment remains unchanged.

The real config entry, Device.connect, legacy XOR TCP transport,
TPLinkDataUpdateCoordinator, TPLinkSwitch, state registry, switch service
and entry unload are exercised. The peer binds only to loopback, rejects
unknown commands and returns fixed synthetic device information. The
test enables sockets with the harness fixture and restricts hosts to
127.0.0.1. Discovery is mocked to prevent broadcasts; platform forwarding
is limited to the switch platform; network, ffmpeg and stream are marked
loaded rather than exercising their startup. The test does not validate
other TP-Link platforms, discovery, media, physical devices, modern Tapo
protocols or all installation dependencies. Unload leaves an unavailable
restored state, and the peer must receive no requests for six seconds
(longer than the five-second normal polling interval).

## Historical stable blocker and pre-release candidate

The real config-flow import also requires ffmpeg and stream dependencies.
The observed HA 2026.11.3 stream manifest pins av==19.0.0, which uv
reported as yanked because of a double-free during audio decoding with
custom channel layouts. The disposable exploratory environment also
required PyTurboJPEG==1.8.3, ha-ffmpeg==3.2.2 and numpy==2.3.2. It was not
a fully hash-locked or audited environment. No media was decoded.
Do not install this dependency set as an accepted runtime or override
Home Assistant's exact dependency pin. This pilot is recorded for
engineering feasibility only; no installation recipe or CI promotion
is provided until a compatible non-yanked upstream dependency set is
verified and audited.

Local macOS Python 3.14.7 exploratory result: 1 passed, 5 deprecation
warnings, 6.36 seconds. The seven observations are stages of one test,
not seven independently executed cases. This does not close the
independent review or bundled integration acceptance gates.

## Checkpoint 177: upstream remediation candidate

On 2026-12-02 PyPI still reported 2026.11.3 as the latest stable HA
and matching official harness, but both 2026.12.0b6 distributions were
published. The b3, b5 and b6 tagged stream manifests pin av==19.0.2
and TP-Link pins python-kasa[speedups]==0.13.0. PyPI metadata confirmed
that av 19.0.2 and both b6 distributions were not wholly yanked.
The historical stable av 19.0.0 pin remains yanked.

A separate disposable Python 3.14.7 macOS environment resolved the
official beta harness and manifest pins without dependency overrides.
The exact installed 132-distribution inventory was scanned by
pip-audit 2.10.1 with complete coverage and zero known findings.
The scoped real switch lifecycle passed in 7.87 seconds; upstream
deprecation warnings remain. This is a first-party pre-release
experiment, not an accepted fully locked environment. No discovery,
media, physical-device or unrelated platform acceptance is claimed.
Stable release and full dependency locking are still required before
promotion; no existing stable pins or Studio catalog are changed.

Upstream references:
- https://github.com/home-assistant/core/blob/2026.12.0b6/homeassistant/components/stream/manifest.json
- https://github.com/home-assistant/core/blob/2026.12.0b6/homeassistant/components/tplink/manifest.json
- https://pypi.org/project/av/19.0.2/

## Checkpoint 178: isolated hash candidate

The matching stable 2026.12 release was not yet published at inspection.
requirements-beta.in and requirements-beta.txt record the research
pre-release dependency set, compiled with uv 0.13.12, Python 3.14.2,
universal resolution and SHA-256 hashes. All 144 distinct version pairs
were checked against PyPI metadata; only habluetooth 7.2.2, PyRIC
0.1.6.3 and PyTurboJPEG 1.8.3 lacked non-yanked wheels.

The fixed PyTurboJPEG source is 12,757 bytes, SHA-256
c131591a3990cc57f45a8b2705d6261c25df913a19b1fe88de5e911dbe04a1d4.
Its setup.py uses setuptools and declares numpy at runtime.
Two local offline builds with the existing locked build tools and
SOURCE_DATE_EPOCH=1704067200 yielded identical wheel SHA-256
9909db17edda43a7d11a31723bf17326cbb5b71579dca525e3cecc3c27d55971.
This is same-host reproducibility, not a portable build attestation.

Research-only preparation, from a trusted checkout and Python 3.14.2+
within 3.14 with uv 0.13.12 and the native build prerequisites:
first produce a verified local HA probe with scripts/probe_ha_wheels.py.
Obtain the exact PyTurboJPEG archive from PyPI and verify it with
scripts/build_pyturbojpeg_wheel.py. Then run:

    python scripts/build_pyturbojpeg_wheel.py /path/to/pyturbojpeg-1.8.3.tar.gz --output-dir jpeg-candidate
    python scripts/prepare_tplink_candidate.py --ha-probe ha-probe --jpeg-build jpeg-candidate --output-dir tplink-candidate

The preparation checks the three observed wheel digests, replaces only
the three source hashes, retains unsigned build evidence and refuses an
existing output directory. Only use trusted local build directories;
this is not a sandbox. Do not redistribute any candidate wheels.
The original source lock is not directly installable with wheel-only
mode. In a separate research environment the resulting scratch lock
was installed with required hashes and wheel-only mode, and the complete
132-package inventory had zero known findings. The real scoped switch
lifecycle passed in 7.53 seconds (five upstream deprecation warnings).
The preparation script reproduced the exact installed scratch lock
bytes; a tampered wheel was rejected before output creation.
No default Studio or hosted CI changes. Stable upstream acceptance,
cross-platform testing and independent evaluation remain open.

## Checkpoint 179: manual research matrix

The separate TP-Link lifecycle research workflow is restricted to
manual dispatch on the FlyzDev/fixturekit main branch. It builds the
three fixed archives, installs the hash-checked research environment,
requires a complete zero-finding advisory inventory, and runs the
single scoped lifecycle test on Linux/macOS. Evidence contains scratch
lock bytes, unsigned build manifests, audit inventory and counts-only
test results; no source archives, wheels or raw JUnit XML are uploaded.
A failed, skipped or missing test is not accepted. This is research
validation, not a promotion into the accepted Studio catalog.

Local macOS preparation reproduced the previously installed scratch
lock, the fixed JPEG download/build matched the earlier wheel digest,
and the lifecycle passed in 6.40 seconds. The matching stable HA
release remained unpublished at inspection. Hosted acceptance pending.

## Checkpoint 180: fixture projection of real integration observations

The lifecycle now calls published FixtureKit Alpha 8 on the actual Kasa
device sys_info obtained by the built-in TP-Link integration. The explicit
allowlist retains only relay_state (integer 0 or 1). Synthetic MAC and
device identifiers are present in the source but omitted from the
projected fixture, which must pass the heuristic audit. Baseline,
external change, service-driven change, stale data during disconnect
and fresh recovery are checked. The unavailable entity state is asserted
separately from the cached relay data; a cached value is not proof of
availability. Local locked macOS execution passed 1/1 in 6.38 seconds.
No raw device information is published. This is still one lifecycle
test, not five separate acceptance cases.

Manual research run 46894147211 was dispatched on fa081e9 after the
workflow became registered; it tests the previous lifecycle revision.
The new projection assertions require their own hosted verification.

## Checkpoint 181: first hosted research acceptance

Manual run 46894147211 at fa081e9 passed both Linux and macOS
jobs. Downloaded evidence was checked against the exact Git
revision: original and scratch lock hashes match, and only the
three fixed source digests were replaced. All 22 recorded HA
toolchain input digests matched source. Both lifecycle summaries
record one passed test, zero failures/errors/skips. Installed
inventories had complete advisory coverage: Linux 129 packages,
macOS 132, zero known findings on both. PyRIC and PyTurboJPEG
observed wheel hashes match across the two hosted platforms and
the previous local builds; native habluetooth hashes differ by
platform. No wheel bytes were uploaded, so these are verified
recorded digests, not independent wheel-byte verification.
Second manual run 46894627362 at e403ba3 was dispatched for the
new FixtureKit projection assertions; results remain pending.
Stable HA 2026.12 and its official harness remain unpublished
at inspection. No accepted Studio scope changes.

## Checkpoint 182: polling and reload

Manual run 46894627362 at e403ba3 passed both OS jobs with the
FixtureKit projection checks. Downloaded evidence verified against
source, exact scratch hashes and complete advisory coverage:
Linux 129 packages, macOS 132, zero known findings.

The scoped lifecycle additionally now requires an actual scheduled
poll after a device-side state change (no explicit refresh), a new
TCP request, and a state_changed event. After unloading, it verifies
that requests stop, then sets up the same entry again and checks fresh
network data, a new coordinator and the same registry identity and
unique ID. It unloads the entry again. The initial local experiment
stalled and was terminated; marking the event listener as a HA callback
and using a bounded external test invocation resulted in a pass
(11.17s). The precise cause of the initial stall is not independently
established. The research workflow's test step now has a three-minute
timeout. New hosted acceptance remains pending. Stable upstream
release and full integration scope remain outside acceptance.

## Checkpoint 183: single-command local research runner

From a trusted checkout, on Linux/macOS with Git, a native compiler
and uv available, run the following separate research command:

    uv run --no-project --python 3.14 --with uv==0.13.12 --with pip-audit==2.10.1 python scripts/run_tplink_research.py --output-dir tplink-evidence

The selected output directory must not exist. Python 3.14.2+ within
3.14, uv 0.13.12 and pip-audit 2.10.1 are checked before creating it.
The runner builds the fixed wheels in temporary scratch, installs a
fresh hash-required wheel-only environment, requires a complete
zero-finding dependency audit, and runs the scoped lifecycle. It
strips ambient Python, pip, uv and pytest overrides; it is not a
sandbox. Temporary wheels, sources, environment and raw JUnit XML are
discarded. The output contains the exact scratch lock, unsigned
build/toolchain evidence, inventory, advisory results, counts-only
lifecycle and execution summaries. Failures are nonzero; a failed
preflight creates no output. Subprocess calls have stage-specific
deadlines, not a process-tree containment guarantee.

Hosted run 46895569613 at 639764d passed both OS jobs including
scheduled polling and reload. Downloaded evidence reverified:
Linux 129 packages, macOS 132, zero known findings. The new local
runner passed from a fresh macOS environment in 80.25s overall,
with the lifecycle passing in 12.93s, 132 audited packages and seven
retained evidence files. The manual research workflow now invokes
the same runner; its new hosted verification is pending.
Stable HA 2026.12 still unpublished at inspection. This remains
a pre-release switch-only research pilot, not an accepted Studio
catalog entry.

## Checkpoint 184: deterministic test bootstrap

Shared runner CI 46896280015 at 32484d7 passed macOS but failed
Linux during pytest plugin autoload, after successful locked
installation and complete zero-finding audit of 129 packages.
The observed failure was httpx imported before Home Assistant's
httpx2 alias initialization. Reproduced locally by importing
respx.plugin before homeassistant. The runner now imports Home
Assistant first, disables automatic pytest plugin discovery and
loads only the fixed HA bootstrap, asyncio and socket plugins.
The real locked macOS lifecycle passed with this explicit
bootstrap in 11.91s; four runner regressions and all 15 workflow
policy checks passed. Linux correction requires hosted confirmation.
No dependency pin changes. Stable HA 2026.12 still unpublished.

## Checkpoint 185: shared runner hosted acceptance

Run 46896796862 at 0fced56 passed both Linux/macOS jobs with
deterministic pytest bootstrap. Downloaded all seven evidence
files per platform. Verified exact source-lock and scratch-lock
hashes, three source digest substitutions, all 22 recorded HA
toolchain input digests, execution and lifecycle counts, and
complete advisory coverage (Linux 129/macOS 132, zero known
findings). The previous Linux startup regression is resolved
for this tested revision. The main README and independent
evaluation guide now link to this optional advanced research
pilot. The matching stable HA 2026.12 release was not yet
published at inspection; no Studio catalog promotion.

## Offline verification of retained CI evidence (checkpoint 191)

Download the seven-file TP-Link research artifact from a trusted
GitHub Actions run. In a repository checkout containing that exact
commit, verify the retained evidence without starting HA or installing
dependencies:

    python scripts/verify_tplink_research.py /path/to/tplink-research-evidence-ubuntu-24.04 --revision 19127c21b44b7316a6765471c71bc780fb017b72 --legacy-seven

The example revision corresponds to run 46897968659. The verifier
requires the exact seven filenames, bounded regular files, unique
JSON keys, original and scratch lock hashes, three fixed source
substitutions, eleven HA toolchain source digests, exact advisory
inventory coverage and passing execution/lifecycle summaries.
Use a trusted, non-concurrently-modified artifact directory and
trusted Git checkout. This is offline consistency verification,
not a signature, independent execution attestation or validation
of wheel bytes (not retained). The current evidence does not hash
every TP-Link source file or establish a chain of custody.

## Checkpoint 192: source-bound research manifest

Successful new research runs retain an eighth file,
research-manifest.json, with the observed Git revision, 15 fixed pilot
source hashes and hashes of all seven other retained evidence files.
The runner compares its source snapshot before and after execution.
The verifier requires the new manifest by default and compares source
hashes with the selected exact Git revision. A local dirty checkout
can produce a result that fails this revision check. The explicit
--legacy-seven option is reserved for historical seven-file bundles;
it does not claim the new source coverage. The manual research workflow
now runs the offline verifier before accepting a successful run.
The manifest is unsigned and cannot establish execution authenticity,
complete dependency provenance or independent acceptance.

## Checkpoint 193: loopback test environment boundary

The research lifecycle subprocess now receives a small allowlist
of host environment settings and a disposable HOME/XDG directory.
It does not inherit ambient token variables, SSH agent sockets or
proxy configuration. Build, installation and audit subprocesses
retain the previous trusted-host environment policy because they
need native toolchains and network access. This is not filesystem
or process sandboxing. Runner mock regressions now use a synthetic
environment so a mock assertion cannot render real environment
credentials. The real lifecycle passed locally in the existing
hash-locked environment with the restricted test environment.
Fresh hosted verification remains pending.

The preceding manifest run 46901275421 passed both Linux/macOS
jobs. The downloaded eight-file bundles each passed offline
verification against a60ad19, including all 15 pilot source
hashes and 11 HA toolchain input hashes.

## Checkpoint 194: projected switch trace

Successful runs now retain switch-trace.json, seven observed states
with FixtureKit's projected relay fixture and coordinator availability.
The disconnected state retains relay=0 as cached data, not a fresh
device reading. No raw device identity, address, timestamp or request
payload is retained. Replay the fixed synthetic observations offline:

    python scripts/tplink_trace.py /path/to/switch-trace.json

This validates the exact seven observations and prints their state,
relay value and freshness. It is not a general protocol replay engine.
The version-2 research manifest binds nine total files (eight evidence
files and the manifest) and 16 fixed pilot source hashes. Old eight-file
manifest bundles require --legacy-eight; older seven-file bundles use
--legacy-seven. The actual locked macOS lifecycle emitted the new
trace and offline validation passed. Fresh hosted v2 acceptance pending.

The [offline consumer example](../tplink-replay/README.md) demonstrates how to reuse the recorded trace with the published pytest hook, without installing Home Assistant.

## Checkpoint 201: active lock inventory coverage

Offline verification now checks exact installed package names and versions
against the active platform requirements in the retained scratch lock,
before checking the advisory report. The supported marker grammar is
limited to the fixed CPython Linux/macOS research lock; other markers
fail closed rather than being evaluated as arbitrary expressions.
This is a check of recorded consistency, not proof of installed bytes,
a fresh advisory scan or independent attestation.

## Checkpoint 203: inventory gate before execution

The research runner now compares the installed package/version inventory
with the active scratch lock before starting the advisory scan or
lifecycle test. Mismatches fail at the inventory stage and cannot be
reported as a passing lifecycle. The offline verifier retains the same
check. Actual existing macOS locked inventory (132 packages) matched;
a simulated mismatched install stopped before audit and test execution.
Fresh hosted acceptance pending.

## Checkpoint 204: committed-input preflight

Before creating scratch or an evidence directory, the runner compares
the recorded pilot source hashes and fixed HA toolchain input files to
the selected committed Git revision. Uncommitted changes to these
inputs are rejected. The seven direct dependency pins must match
the active lock for the current platform; this checks names and
versions, not extras resolution semantics. Unrelated working-tree
changes are outside this check. Source hashes are still checked again
after execution. This is not isolation against concurrent mutation.

## Checkpoint 205: recorded wheel metadata consistency

The offline verifier checks the recorded wheel names, candidate status,
Python minor and patch, platform, architecture, ABI and tool version
against the fixed research scope. The two pure Python wheel build
epochs must match the fixed epoch. Four HA probe output digest entries
must have the expected names and digest format; their output files are
not retained, so their bytes cannot be independently checked here.
Native wheel tags are restricted to the documented Linux/macOS
architecture families. This is metadata consistency, not binary
verification or provenance attestation.

## Checkpoint 311: stable release available, candidate lock only

On 2026-12-02, HA and the matching official pytest-homeassistant
2026.12.0 stable wheels were published (19:19 UTC); PyPI metadata
confirmed non-yanked wheels and exact matching HA dependency. The
stable tagged stream manifest pins av 19.0.2, PyTurboJPEG 1.8.3 and
numpy 2.3.2; TP-Link retains python-kasa[speedups] 0.13.0. PyAV
19.0.2 has non-yanked wheels. Separate requirements-stable.in/.txt
were resolved using the existing uv 0.13.12 tool, Python 3.14.2 universal
hash generation. The candidate uses published FixtureKit Alpha 9.
This is resolution only: native wheel preparation, full inventory
audit and stable lifecycle execution remain required. The accepted
pre-release runner and lock are unchanged. Do not promote into
Studio or install the candidate as a production environment yet.

Sources: [HA release](https://github.com/home-assistant/core/releases/tag/2026.12.0),
[official harness](https://pypi.org/project/pytest-homeassistant/2026.12.0/),
[stream pin](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/stream/manifest.json),
[TP-Link pin](https://github.com/home-assistant/core/blob/2026.12.0/homeassistant/components/tplink/manifest.json).

## Checkpoint 312: local stable lifecycle acceptance

Mac mini ARM64, Python 3.14.7, uv 0.13.12, pip-audit 2.10.1.
Built all three fixed source wheels with the existing locked native
build tooling; patched only their source hashes in the separate stable
lock. Installed 132 distributions in a fresh hash-required wheel-only
environment, exact active inventory matched and complete advisory
scan reported zero known findings. A disposable copy of the accepted
lifecycle test changed exactly three version assertions (HA/harness
2026.12.0 and FixtureKit 0.1.0a9); all test operations unchanged.
Original SHA-256 3f23b3a12034fba27a81472d7b3a02cbed37df6396e518ec8d262aea63e3564a;
modified SHA-256 fec7aa37c97c274df841a8fdc31c83fd95b704f51e5c065b5366759ce3825ea2.
Restricted test environment, explicit pytest bootstrap, one passed
in 13.56s (five upstream deprecation warnings). All seven observations
validated; trace SHA-256 identical to the historical synthetic trace
0469ef5118c31f76fb7e6be980df5a7b6c6b442ae9834abb8fd8e662a79be822.
This is a local scoped stable test, not a full integration or independent
acceptance. The beta research runner was not modified. Stable reusable
runner and hosted Linux/macOS validation remain open; no catalog promotion.

## Checkpoint 313: explicit stable runner mode

The existing runner accepts --stable to select the separate stable
lock, exact stable versions, and schema 3 evidence. The default remains
the historical beta mode; its schema 1/2 verification is preserved.
Use the same trusted checkout and locked research tools as before:

    python scripts/run_tplink_research.py --stable --output-dir stable-evidence
    python scripts/verify_tplink_research.py stable-evidence --stable --revision FULL_GIT_SHA

The separate manual read-only stable workflow is restricted to Linux
and macOS on main. No default Studio catalog or published distribution
changes. Stable hosted acceptance remains open.

## Checkpoint 314: hosted stable research acceptance

Manual run [46953164577](https://github.com/FlyzDev/fixturekit/actions/runs/46953164577)
at 288d99f42d8deabfd2a36cc7840768097aa12a3c passed Linux and macOS.
Both nine-file evidence bundles downloaded and independently
rechecked by the repository verifier against that revision: 19 pilot
source hashes and 11 toolchain input hashes per platform, three exact
source-to-wheel hash substitutions, active inventories and complete
advisory coverage (129 Linux, 132 macOS; zero known findings). Both
scoped lifecycle tests passed, seven observations each, trace bytes
identical to each other and the historical replay trace. Evidence is
unsigned; this is first-party scoped stable acceptance, not independent
attestation, physical-device, full integration or Studio catalog acceptance.
No change to published artifacts or default catalog.
