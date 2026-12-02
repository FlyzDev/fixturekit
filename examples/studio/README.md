# FixtureKit Studio — local report viewer

The first Studio component renders the bundled Lab v1 JSON report as a
standalone HTML dashboard. It requires Python's standard library only.
There is no server, JavaScript, remote asset, or connection to Home Assistant.

Inspect the [recorded Studio demo](https://flyzdev.github.io/fixturekit/studio-demo/) before installing anything. It contains four synthetic reports from a completed first-party CI run, not live results.

From a trusted current source checkout, reproduce the recorded dashboard
using Python 3.9+ alone, without optional dependencies or network access
after checkout:

    python -m examples.studio.collect_reports --demo --output-dir studio-demo-local

Open `studio-demo-local/dashboard.html`. This is report collection,
not a new test execution. Use `--scope consumers` or `--scope climate`
to collect only those recorded reports. Choose a new output directory.
On Windows, use the Python launcher or executable available on your PATH.

## Portable offline distribution

Download [Studio Offline P1](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-offline-p1.zip)
and its [SHA-256 checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-offline-p1.zip.sha256).
Verify the archive digest, extract into a trusted new directory, and
run the included README commands with Python 3.9+. No repository
checkout or third-party packages are needed for the offline tools.
Live execution and prerequisite checks remain source-checkout only.
This experimental archive is separate from the published Core wheel.

### Single-file executable archive

Download [Studio Offline P1 ZipApp](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-offline-p1.pyz)
and [SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-offline-p1.pyz.sha256).
Verify the executable archive before running:

    python fixturekit-studio-offline-p1.pyz --help
    python fixturekit-studio-offline-p1.pyz demo --output-dir baseline
    python fixturekit-studio-offline-p1.pyz authored-demo --output-dir current
    python fixturekit-studio-offline-p1.pyz compare baseline current --format html --output comparison.html

The authored demo returns exit 2 intentionally and leaves a complete
verified collection. No extraction or installation is needed; embedded
demo reports are materialized into a temporary directory during execution.
This remains an experimental offline application, not the live runner
or the installed Core package. See ZIPAPP.md for details.

## One Studio command

From a trusted source checkout, run:

    python -m examples.studio --help
    python -m examples.studio demo --output-dir studio-demo-01
    python -m examples.studio verify studio-demo-01
    python -m examples.studio summary studio-demo-01

Open the generated dashboard.html in the demo directory. To execute
the supported synthetic consumer catalog rather than view recorded data:

    python -m examples.studio check --scope consumers
    python -m examples.studio run --scope consumers --output-dir studio-run-01

The same entry point exposes render, compare, history and github-summary.
Use COMMAND --help to see each tool's options. Existing individual module
commands remain supported, and underlying exit codes and output rules
are preserved. Studio remains experimental source-checkout tooling,
not an installed command in the published Alpha 9 Core wheel.

## Experimental desktop workspace

Alternatively download the experimental [Desktop P2 ZipApp](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-desktop-p2.pyz)
and [checksum](https://flyzdev.github.io/fixturekit/downloads/fixturekit-studio-desktop-p2.pyz.sha256).
Verify the executable archive before running:

    python fixturekit-studio-desktop-p2.pyz desktop

The P2 archive includes the offline P1 commands and optional Tk desktop
tools, but not the live runner. See DESKTOP_PORTABLE.md.


From the trusted source checkout, with Python Tk support and a graphical
desktop session:

    python -m examples.studio desktop

For a first visit, choose Create demo workspace and select an existing
parent directory. Studio creates a new fixturekit-demo-workspace
directory with two verified snapshots and a disclosure README. Both
collections are selected automatically, and the history window opens
with the new history already selected. The current example is authored
and intentionally non-passing, not evidence of a real regression.
Existing workspace directories are never overwritten; choose a
different parent if necessary. An interrupted write may leave partial
output.

Select completed collection directories for baseline and current.
Inspect either collection, compare same-scope inputs, or save a new
dashboard, comparison HTML or Markdown summary. The desktop window
does not run live tests or open unverified HTML. Exported files may
be opened manually in a browser. Existing files are never overwritten.
Open Snapshot history to select an existing dedicated history folder
(or create an empty one through the folder dialog). Save the selected
current collection under a new snapshot name, or select a verified
record and use it as baseline/current. The list verifies all snapshots
and selection verifies the chosen record again. No delete or overwrite
operation is provided.

Tk support depends on the local Python installation; use the offline
CLI if Tk or a graphical display is unavailable. The immutable P1 downloads do not include the desktop interface.

## First live run (recommended)

Start with the recorded demo above. For your first actual test run, use
this smaller consumer catalog; the full catalog adds the climate labs.

    python3 -m examples.studio.run_all --check --scope consumers
    python3 -m examples.studio.run_all --scope consumers --output-dir studio-first-run

Open `studio-first-run/collection/dashboard.html` after collection completes.
If the output directory exists, pick a new name, such as studio-first-run-02.
If collection is incomplete, inspect `execution.json` and the retained
reports before retrying. The runner prints these next steps without exposing
absolute paths; JSON stdout remains unchanged.

## Platform support

The published Core, offline viewer and consumer scope have been exercised
on Linux, macOS and Windows. The complete live catalog has passed on
Linux and macOS. Native Windows is limited to the consumer scope for live
execution: the pinned Home Assistant runner imports Unix-only fcntl and
resource modules. A full Windows attempt produced 34 recorded passes and
two climate integration errors, not a 36/36 pass.

On native Windows, select `--scope consumers` explicitly for both preflight
and execution. Full and climate preflight now return exit 2 before starting
any child tests or creating output. For the climate lab use Linux/macOS.
WSL may provide a Linux environment, but WSL has not been tested here.
Completed climate JSON reports can still be viewed and collected on Windows.
The original full Windows acceptance gate remains open.

## Run the complete Studio catalog

From a trusted FixtureKit source checkout, with Python 3.9+, Git and uv
available on PATH. Check local prerequisites without running tests:

    python3 -m examples.studio.run_all --check

Then run the catalog:

    python3 -m examples.studio.run_all --output-dir studio-full-01

The runner executes the two climate cases using Python 3.14 and the two
consumer cases using separate dependency environments (Python 3.14 for Cosa, 3.13 for Kasa). It uses
fixed commands and reviewed dependency pins, and clones the pinned public
Cosa checkout into a temporary directory. Dependency setup and upstream
fetches require internet access; no real device calls are involved.
Use `--scope climate` or `--scope consumers` for a smaller fixed catalog.

Each completed, validated report is retained in `reports/`. If every
selected report is present and consistent with its process exit code,
`collection/dashboard.html` and `collection/manifest.json` are generated.
Open that dashboard locally in a browser. `execution.json` records the
status of each selected observation and whether collection completed.
Progress messages and elapsed case times go to stderr; stdout remains
JSON for scripting. Use `--quiet` to suppress progress. The prerequisite
check checks tool availability, the known native Windows climate restriction
and local requirement files; it does
not test internet access or resolve dependencies.
A missing or invalid report cannot produce an overall pass, and later
observations still execute after a failed child. Valid test failure/error
reports are preserved.

The output directory must be new. Exit codes: 0 pass, 1 unexpected test
behavior, 2 execution/report/collection error. Child stderr is not included
in output. Incomplete observations record fixed reason codes, including
child-timeout, child-output-limit, child-output-read-failed,
consumer-setup-failed, consumer-revision-mismatch,
missing-or-invalid-report, child-result-mismatch, locked-requirements-missing,
locked-environment-failed, locked-install-failed and execution-or-output-error.
For detailed diagnosis use the individual example commands below.
Captured child stdout is limited to 64 KiB before writing any report.
Oversized or timed-out children produce no validated report. Stderr is
discarded. On POSIX, failed commands terminate their process group (including
quiet setup commands); Windows terminates the direct child only.
Detached descendants may retain handles or write their own files. Each command has a timeout;
these are separate dependency environments,
not OS security sandboxes, complete process-tree or resource isolation,
or a guarantee of a fully locked transitive dependency graph. Only run
trusted code and synthetic examples. Network Chaos is available in explicit network scopes and the opt-in extended catalog. A separate manual Unified Studio execution workflow runs the full catalog
on Linux/macOS and the explicitly limited consumer catalog on Windows,
including an early rejection check for unsupported Windows scopes.
The full native Windows acceptance gate remains open.

## Recover from an incomplete Studio run

The runner's exit 2 means execution or collection did not complete as
expected. Open `execution.json` in the chosen output directory and look
at `results`. An observation with `report: false` has no validated report;
a retained report with status fail or error is different. Do not interpret
an incomplete collection as a passing run.

| Reason or symptom | Next step |
| --- | --- |
| Missing prerequisites | Run `--check --scope consumers` (or your chosen scope); make Git and uv available on PATH and verify the checkout contains the requirements files. |
| Output directory already exists | Choose a new --output-dir. Keep the old directory for comparison. |
| locked-environment-failed / locked-install-failed / locked-requirements-missing | Verify the checkout lock files, supported Python minor, uv and public wheel availability. Do not bypass hash verification. |
| child-timeout | Verify the pinned Python environment and public dependency downloads; try the smaller scope or the individual example below. |
| consumer-setup-failed / consumer-revision-mismatch | Check access to the public Cosa repository and the pinned revision. Do not substitute a different revision just to get a pass. |
| missing-or-invalid-report | Check whether the individual example can run with its documented dependencies. This code can also mean the child never produced a valid report. |
| child-output-limit / child-output-read-failed | Inspect the individual example locally; do not relax the report size limit or import arbitrary stdout as a report. |
| child-result-mismatch | Check the individual example's exit status and its fixed report identity; do not edit results to force a match. |
| execution-or-output-error, or collection incomplete with all reports present | Check the output directory, available disk space and permissions; keep the existing evidence and retry in a fresh directory. |

Use the individual example instructions in [Climate](../scenario/README.md),
[Cosa](../diff/cosa/README.md) or [Kasa](../diff/kasa/README.md) to diagnose
one observation. The unified runner intentionally discards child stderr
and does not expose private paths. These are recovery suggestions, not
precise diagnoses.

You can render a retained, validated report without re-running its engine:

    python3 examples/studio/render_report.py studio-first-run/reports/kasa-energy.json > kasa-review.html

Only run that command if the named report exists; choose a new HTML filename.
This is a view of one supplied report, not a complete catalog result. Check
`execution.json` for missing observations before relying on the dashboard.
Share only reviewed synthetic information, not private paths or raw diagnostics.

## Run Studio

Advanced: climate-only runner. For a first run, use the recommended consumer
catalog above.

List the reviewed bundled scenarios (no Lab dependencies required):

    python3 -m examples.studio.run_studio --list

Run both scenarios and generate a dashboard in one command from the
repository root (Git and uv required):

    uv run --no-project --python 3.14 --with-requirements examples/scenario/requirements-lab.txt python -m examples.studio.run_studio --output-dir studio-run-01

Open `studio-run-01/dashboard.html` in your browser. Each scenario's JSON
report is saved alongside it. Add `--scenario climate-frozen` to run just
the frozen sensor case. The output directory must not exist; previous
reports are never overwritten by the runner. Valid failing/error reports
are retained and other selected scenarios still run. Exit codes: 0 all
passed, 1 test failure, 2 execution/report error. Unexpected output
errors may leave a partial directory. Setup needs internet access;
scenario replay and HTML rendering do not.

This is a command-line execution entry point, not a browser control
service. Only the fixed bundled scenario catalog is executable.

## Render existing reports

From the repository root, run the [Lab](../scenario/README.md) and save its
JSON output to a new file:

    uv run --no-project --python 3.14 --with-requirements examples/scenario/requirements-lab.txt python examples/scenario/run_lab.py > lab-report.json

The Lab exit status indicates success or failure. Even a failing Lab can
produce a useful report. Render it separately:

    python3 examples/studio/render_report.py lab-report.json > lab-report.html

## View compatibility observations

Render a completed [Cosa compatibility matrix](../diff/cosa/README.md#generate-a-compatibility-report)
without installing the consumer, Home Assistant, or DeepDiff:

    python3 examples/studio/render_report.py compatibility.json > compatibility.html

The viewer accepts fixed Cosa and Kasa energy v1 case vocabularies,
with the respective pinned consumer revision or package version. It validates the case order, allowed categories,
bounded integer counts, summary totals and expectation-match flags.
An expected rejection is not a failed test. A mismatch can also be a
normalized-value assertion failure. The report does not establish
provenance, device safety or general firmware compatibility.

Combine the compatibility matrix with existing Lab reports:

    python3 examples/studio/render_report.py recovery.json frozen.json compatibility.json > dashboard.html

For [Kasa energy observations](../diff/kasa/README.md#compatibility-matrix),
normalization, conversion errors, invalid values and policy checks not
run have distinct outcomes. Render both consumer reports together:

    python3 examples/studio/render_report.py compatibility.json kasa-compatibility.json > consumers.html

In mixed dashboards, aggregate test counts include compatibility cases;
passed means an observed case matched its reviewed expectation. The
compatibility matrix has a separate horizontally scrollable table for
narrow screens. No client-side scripts or remote assets are required.

## Collect completed reports in one directory

The standard-library-only collector joins reports produced in separate
environments without rerunning tests. The default scope requires exactly
one of each of the four supported report identities:

    python3 -m examples.studio.collect_reports --output-dir studio-collection recovery.json frozen.json compatibility.json kasa-compatibility.json

Use `--scope consumers` for exactly the two compatibility reports, or
`--scope climate` for exactly the two Lab reports. Input order does not
matter; output order is fixed by the chosen scope. Missing, unexpected,
duplicate or invalid reports are rejected before any output is created.

The new directory contains canonical JSON reports, a combined HTML
dashboard and a version-1 manifest with the scope, report identities,
statuses, aggregate counts and SHA-256/byte lengths of the generated
files. The manifest is written last. Output cannot overwrite an existing
directory. I/O errors can leave partial files; do not treat such a
directory as a successful collection. The hashes describe generated
bytes, not original source bytes, authenticity or common run provenance.
Supplied reports can come from different revisions or times.

Exit codes: 0 all reports passed, 1 at least one failed and none errored,
2 an error report or collection error. Valid failed/error reports are
retained. A successful collection is not a new test run.
Hosted comparison jobs collect their two successful consumer artifacts
without installing or executing the consumer engines again; the climate
workflow publishes its reports separately.

## Compare multiple reports

Supply two or more existing reports (up to 32, each limited to 64 KiB):

    python3 examples/studio/render_report.py recovery.json frozen.json > dashboard.html

The dashboard summarizes all supplied runs with overview cards, check counts,
and links to each detailed report. Non-passing reports are highlighted for
review, and compatibility mismatches show the expected category and outcomes.
Each report has a return-to-overview link in a multi-report dashboard. Table regions are keyboard-focusable and named by run, with explicit row and column headers. The layout includes narrow-screen tables and a light print stylesheet. These structural checks do not replace browser or assistive-technology acceptance.
An error takes precedence over a failure, and any failure prevents an overall
PASS. Counts are summed across supplied reports, including repeated runs.
The order is the supplied file order, not a verified history or timestamp.
Invalid input in any report rejects the entire dashboard.

Open the HTML file locally in a browser. It displays overall status,
passed/failed/skipped counts, and the status of each expected stage,
including stages that did not run. Use fresh output filenames to avoid
overwriting previous reports.

The viewer accepts only the bundled climate-recovery, climate-frozen, Cosa compatibility and Kasa energy compatibility v1 schemas
and checks version, exact fields, stage order, counts and consistency.
Malformed, oversized, duplicate-key or incomplete success reports are
rejected; the viewer returns exit code 2 and no HTML on invalid input.
The HTML uses no scripts or external dependencies. Rendering succeeds
with exit code 0 even for a valid report of a failing Lab.

This is not a live control panel, a test execution service, an arbitrary
report format, or proof of report authenticity. It does not execute
tests or change any device. Headless Chrome smoke checks passed for two actual Lab reports at
1440×1000 and 390×844, including navigation and horizontal overflow.
Manual visual review, other browsers and additional report schemas
remain to be evaluated.

Run viewer regression tests:

    python3 -m unittest discover -s examples/studio -v

## Optional network scope

Build the trusted pinned Toxiproxy binary following the
[loopback pilot instructions](../network-chaos/README.md). On Linux or macOS:

    export FIXTUREKIT_TOXIPROXY="/absolute/path/to/toxiproxy-server"
    python3 -m examples.studio.run_all --scope network --check
    python3 -m examples.studio.run_all --scope network --output-dir studio-network

This scope uses uv with Python 3.12 and released FixtureKit alpha 8.
It does not download or authenticate the supplied proxy executable; verify
the upstream source revision yourself. The runner produces three case outcomes,
a dashboard and manifest. Native Windows is not accepted for this scope.
It remains separate from the default all scope and recorded demo.
To collect a previously generated network report without execution:

    python3 -m examples.studio.collect_reports --scope network network-chaos.json --output-dir collected-network

The pilot uses a synthetic HTTP client and loopback only; it is not real
consumer resilience acceptance.

The explicit `kasa-network` scope uses the same prerequisites and the
pinned python-kasa 0.13.0 client. It produces five transport fault and
retry observations; it is not part of the recorded demo or default scope:

    python3 -m examples.studio.run_all --scope kasa-network --check
    python3 -m examples.studio.run_all --scope kasa-network --output-dir studio-kasa-network

The explicit `ha-network` scope uses the same proxy prerequisites with
Python 3.14 (at least 3.14.2), Home Assistant 2026.11.3 and python-kasa 0.13.0:

    python3 -m examples.studio.run_all --scope ha-network --check
    python3 -m examples.studio.run_all --scope ha-network --output-dir studio-ha-network

Three cases exercise coordinator availability, scheduled state recovery
and entity unload against a synthetic peer. This does not test the
bundled TP-Link integration. The default all scope and demo remain unchanged.

## Extended catalog

With the pinned Toxiproxy executable configured as above, Git, uv and
a native compiler available, run all seven report identities (47 checks) on Linux/macOS:

    python3 -m examples.studio.run_all --scope extended --check
    python3 -m examples.studio.run_all --scope extended --output-dir studio-extended

The default all scope remains 36 checks. Extended also needs the climate
lab dependencies and the optional network dependencies. The recorded demo
does not contain network reports, so extended cannot be used with --demo.
For offline collection, supply all seven reports with --scope extended.

## Verify a saved collection

From the same trusted viewer revision, check a collection without running
tests, installing dependencies or writing to it:

    python3 -m examples.studio.verify_collection studio-extended/collection
    python3 -m examples.studio.verify_collection docs/studio-extended-demo

The verifier reconstructs the canonical manifest and dashboard from the
fixed report identities and compares all collection bytes. Exit 0 means
integrity passed, not that the recorded tests passed: inspect report_status
and totals separately. Exit 2 means verification failed. Additional
unrelated files are not checked. Use trusted local directories and the
matching viewer revision; this is not a signature, provenance check,
security sandbox or independent validation of execution.

Studio report inputs must be regular local files, not final symlinks,
directories or FIFOs. Report and manifest reads are capped at 64 KiB;
verification also checks the canonical dashboard length. The verifier
uses each report's captured bytes once rather than reading it again.
Use trusted local directories without concurrent writers.

## Dependency safety

Home Assistant test environments are experimental, not production
recommendations. The historical environment returned advisory findings;
Cosa and HA-network have since moved to 2026.11.3 with clean point-in-time
scans. Other dependency environments remain under review; see [supply-chain review](../../SUPPLY_CHAIN_REVIEW.md).
Use disposable synthetic loopback environments without real credentials
or untrusted network exposure. Offline report inspection requires no
optional dependencies.

### Locked Kasa and HTTP execution

The unified runner creates a fresh temporary uv environment for Kasa
Energy (Python 3.13) and Kasa Network (Python 3.12), installs the matching
[hash-locked wheel requirements](../../requirements/locks/README.md) with
`--require-hashes --only-binary :all:`, then runs the prepared interpreter
directly. No unlocked fallback is allowed. Preflight checks the lock file
exists but does not verify downloads. The HTTP network scope also uses a dedicated one-package hash lock.
Advisory checks run separately in CI; a local test run is not a fresh security audit.

### Experimental HA candidate execution

On Linux/macOS, the CLI now selects the hash-checked candidate path by
default for scopes containing Climate, Cosa or HA Network. It builds the
two fixed source-only dependencies locally and installs the resulting
candidate locks with required hashes and wheel-only installation. Native
Windows consumers retain direct HA pins; native Windows Climate remains
unsupported. The explicit `--ha-candidate` flag still requires the locked
path, and `--ha-direct` explicitly selects the older direct-pin resolution
without transitive hash locks. The selected mode appears in preflight and
execution JSON. Programmatic run() and preflight() callers must still set
ha_candidate=True explicitly.

    python3 -m examples.studio.run_all --scope all --check
    python3 -m examples.studio.run_all --scope consumers --ha-direct --check

    python3 -m examples.studio.run_all --scope climate --ha-candidate --check
    python3 -m examples.studio.run_all --scope climate --ha-candidate --output-dir candidate-climate
    python3 -m examples.studio.run_all --scope consumers --ha-candidate --check
    python3 -m examples.studio.run_all --scope consumers --ha-candidate --output-dir candidate-consumers
    python3 -m examples.studio.run_all --scope ha-network --ha-candidate --output-dir candidate-ha-network

HA Network additionally needs the trusted proxy binary configured as
above. The option also works with all and extended. Both Climate scenarios use
the same candidate lock, with separate disposable environments. The full extended candidate catalog passed 47/47 on each hosted
Linux/macOS platform. The default path remains experimental; compiler
and SDK reproducibility and independent review are not established. Git,
uv, a native compiler and the candidate source checkout are required. Preflight does not execute builds. A successful
source-wheel build is reused only within the current run; each selected
HA report has its own temporary runtime environment. Failed partial
builds are removed and not reused. The shared bundle and all runtime
environments are removed after execution. No cross-run cache is used. The execution summary identifies
the experimental mode; report and collection schemas remain unchanged.
A failed build or install cannot fall back to the unlocked path.
A successful bundle retains its three exact scratch locks, wheel manifests
and unsigned toolchain evidence under ha-candidate-evidence in the run
output, after verifying their recorded digests. No wheel or source archive
is retained there. This evidence is separate from the report collection
manifest and does not attest the runtime or compiler.
This is not a sandbox, a fresh advisory scan or a signed attestation.
Use only trusted disposable synthetic environments.

### Child environment configuration

Unified Studio removes inherited Python, uv and pip configuration
variables (including custom uv indexes, cache settings and interpreter
overrides), disables Python user-site packages and uv configuration
discovery, and only adds the known Cosa source path where needed.
The host environment is not modified. This is a deliberate fixed-catalog
policy: custom uv mirror/cache/offline overrides are not supported by
the unified runner. PATH, proxy/TLS, Git and remaining OS configuration
are trusted. This is not an isolation or secret-removal boundary.
The standalone locked dependency audit, HA wheel builders, candidate
probe and toolchain evidence subprocesses use the same policy. Other
standalone commands and CI shell steps do not apply it automatically.

Current execution pins use published Alpha 9; the supported hosted Studio matrix passed in run 46932673019, with extended Linux/macOS acceptance in 46932673122. Recorded demo collections now contain verified Alpha 8 hosted Linux
reports from runs 46889873850 (all) and 46889147216 (extended). Earlier
Alpha 7 snapshots remain in repository history.

### Review non-passing reports

The current viewer lists non-passing reports in the Needs attention
panel, including single-report views. Execution errors precede failed
expectations, while full report navigation retains input order.
The panel identifies the failed climate stage, mismatched compatibility
case or non-passing network check and links to its report. It distinguishes
a runner failure despite passing recorded checks from ordinary failed
test counts. Matched expected rejections are not listed. These are
summaries of validated report observations, not diagnoses of real devices.
Recorded all-pass dashboard bytes are unchanged.

### Compare passing and non-passing views

The [authored failure demonstration](https://flyzdev.github.io/fixturekit/studio-attention-demo/)
contrasts the historical passing collection with intentionally modified
synthetic inputs: one climate setup error and one Cosa expectation mismatch.
It is not a newly executed test run. The two other reports are unchanged.
Recreate the authored collection in a new directory with:

    python -m examples.studio.attention_demo --output-dir studio-attention-local
    python -m examples.studio.verify_collection studio-attention-local

Integrity passes even though the authored report status is error.
The generic dashboard itself renders supplied data, not provenance.

Each non-passing report now includes a suggested next step based on its
validated status and category. This is fixed local guidance, not automatic
repair, log analysis or a diagnosis of physical devices. A mismatch is
not a reason to relax an expectation without reviewing intended behavior.

### Share a reviewed Markdown summary

From a trusted current source checkout:

    python -m examples.studio.export_summary studio-run/collection --output summary.md

Use the actual completed collection directory and a new output filename.
Omit --output to print the summary to stdout. This verifies the exact
collection bytes before exporting fixed report titles, statuses, counts,
non-passing observations and suggested next steps. It uses the verified
report bytes rather than reading the inputs again. It never posts to
GitHub, includes raw logs or fixture values, or overwrites existing files.
Exit 0 means the export succeeded, not that the supplied tests passed.
Exit 2 means verification or writing failed. Review before sharing.
The output is not execution provenance or a privacy certification.
Older collections may require their original compatible viewer revision.

### GitHub Actions job summary

In GitHub Actions, after executing Studio, use a separate step with
if: always() and:

    python -m examples.studio.github_summary studio-run/collection

The command appends verified Markdown to the runner-provided
GITHUB_STEP_SUMMARY file. A missing or invalid collection appends a
fixed unavailable notice and returns 2. A valid non-passing collection
can be summarized successfully, but the execution step's failing exit
status is preserved. Do not use summary success as a test verdict.
No extra packages or write permissions to the repository are required.

### Compare two collections

From a trusted current source checkout:

    python -m examples.studio.compare_collections baseline/collection current/collection
    python -m examples.studio.compare_collections baseline/collection current/collection --format json --output comparison.json

Both collections must verify against the current viewer and have the
same scope. The caller selects baseline and current order. The comparison
distinguishes pass-to-fail regressions, recoveries, new execution errors,
execution recovery and non-comparable unexecuted stages. Climate results
are compared at stage level, not individual test identity. Changes in
recorded data without a status transition are also indicated.
Exit 0 indicates successful comparison, not passing tests; exit 2
indicates invalid inputs or output failure. Existing files are preserved.
No history database, verified chronology, causality or execution provenance
is implied. Review the output before sharing.

For a standalone visual comparison, use:

    python -m examples.studio.compare_collections baseline/collection current/collection --format html --output comparison.html

Open the resulting HTML locally. The table shows baseline/current status,
counts, transitions and links to changed observations. It has no scripts
or remote assets and retains the same comparison limitations. An authored
comparison is available from the public failure demo landing page; it
is a separate presentation, not part of the collection manifest.

### Keep a local snapshot history

Use a dedicated trusted directory outside the source checkout. Import
completed collections using explicit names:

    python -m examples.studio.history --history studio-history add baseline baseline-run/collection
    python -m examples.studio.history --history studio-history add current current-run/collection
    python -m examples.studio.history --history studio-history list
    python -m examples.studio.history --history studio-history compare baseline current --format html --output history-comparison.html

The first import creates the history directory if its parent exists.
Names use lowercase ASCII letters, digits, hyphens and underscores
(up to 48 characters; Windows reserved device names excluded).
Only verified canonical collection bytes are saved, not execution
logs or unrelated files. Each import uses a new directory and writes
the manifest last. Duplicate names fail without overwriting.
Listing re-verifies every snapshot and shows the collection status,
counts, scope and manifest digest. Identical collections may have
different explicit names. Names are sorted lexically, not by time.
Select same-scope snapshots for comparison. No automatic baseline
promotion, chronology, execution provenance or concurrent writer
coordination is claimed. Use trusted local directories and a single
writer; an interrupted import can leave an incomplete directory that
must be inspected locally before reuse. The list fails closed if a
snapshot is invalid. The history is limited to 128 snapshots.

To view saved snapshots in a standalone read-only HTML index:

    python -m examples.studio.history --history studio-history view --output history.html

Every snapshot is verified before generating the index. Rows are
grouped by scope, with names, statuses, counts and manifest digests.
Open the HTML locally; regenerate to reflect later imports. Use the
displayed names with the existing compare command. The index has no
scripts, remote assets or automatic baseline selection. Snapshot names
are user-supplied; review them before sharing the index. The output
file must be new and outside the history directory.

### Browse named comparisons without a server

    python -m examples.studio.history --history studio-history browse --scope all --output-dir history-browser

Open index.html in the new output directory, expand a baseline and
choose a current snapshot. The bundle contains precomputed directional
comparisons for 2–12 verified snapshots in the chosen scope (up to
132 comparison pages). It is static, read-only and requires no JavaScript
or server. Use the compare command directly for larger histories.
Regenerate the bundle after adding snapshots; it is not a live view.
Keep the output directory outside history and use a new directory.
Snapshot names are user-supplied; review before sharing.

## Optional stable TP-Link lifecycle research (checkpoint 315)

The [stable research pilot](../tplink-lifecycle/README.md) passed
Linux and macOS using HA 2026.12.0 and published Alpha 9. It is not
a bundled Studio scenario. Its separate evidence format records one
lifecycle test and seven observations per platform, not seven tests.
Download the two nine-file research artifacts from
[run 46953164577](https://github.com/FlyzDev/fixturekit/actions/runs/46953164577)
and verify each against the exact source revision:

    python scripts/verify_tplink_research.py PATH_TO_EVIDENCE --stable --revision 288d99f42d8deabfd2a36cc7840768097aa12a3c

Use the resulting counts-only summary alongside Studio reports. Do
not import the research files as Studio collections, combine the
counts, or infer physical-device validation. The artifacts are
unsigned and subject to CI retention; the repository retains the
reviewed synthetic trace and offline replay example. No new catalog
scope or portable viewer release is needed without user demand.
