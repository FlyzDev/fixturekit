# Independent evaluation guide

FixtureKit is experimental. The published Core is 0.1.0a8; the Studio
examples are separate source-checkout tooling. The goal is useful,
reproducible feedback, not endorsements, stars or dependency counts.
No independent evaluation is claimed by the project yet.

## Choose one evaluation

### A. Published Core (approximately five minutes, excluding setup)

Use a new virtual environment and the [current quickstart](QUICKSTART.md).
Install iot-fixturekit==0.1.0a8. Start with the no-checkout audit and
intentional synthetic finding. The Quickstart now also includes a
no-checkout synthetic Tuya conversion; try it before cloning anything.
For the longer trial, clone v0.1.0a8 for its versioned examples. Audit
the bundled synthetic Tuya fixture,
convert the synthetic diagnostic, then audit the resulting candidate.
Check that a synthetic sensitive-field finding returns exit 1 and
invalid JSON returns exit 2. Never use actual device diagnostics.

Report whether the output preserves useful test data, which manual
steps it replaces, and whether it fits an existing test workflow.

### B. Recorded Studio demo (no installation)

Open the [recorded demo](https://flyzdev.github.io/fixturekit/studio-demo/).
Inspect the climate and consumer results. Verify that expected
rejections are distinguishable from failed tests. The snapshot contains
36 recorded checks from four first-party reports, not a live run.
If a source checkout and Python 3.9+ are available, run:

    python -m examples.studio.collect_reports --demo --output-dir studio-review

Compare the generated dashboard with the recorded one. This does not
execute engines or install optional dependencies. The offline integrity
verifier is also available:

    python -m examples.studio.verify_collection studio-review

The [extended recorded demo](https://flyzdev.github.io/fixturekit/studio-extended-demo/)
shows 47 first-party hosted Linux checks, including synthetic network pilots.
Its recorded collection can be verified from the source checkout with:

    python -m examples.studio.verify_collection docs/studio-extended-demo

Integrity is not execution provenance or independent acceptance.

For a visual/accessibility review, check the dashboard on a desktop and
a narrow screen, keyboard navigation, visible focus, horizontally
scrollable tables and print preview. In the dashboard, Tab to a report
link and press Enter; the named report section should receive focus.
Tab to its table, use arrow keys to scroll hidden columns, and try
Back to overview. Raw JSON is a separately labeled landing-page link. Record the browser, viewport and
specific issue rather than a generic pass.

### Optional extension to B: execute the smaller Studio catalog

If you maintain IoT integration tests and have Git, uv and (on Linux/macOS) a native compiler installed, try
the actual consumer scope in the [Studio guide](examples/studio/README.md#first-live-run-recommended).
Record setup separately from test execution. If setup fails, note the fixed
reason code and whether the [recovery instructions](examples/studio/README.md#recover-from-an-incomplete-studio-run)
helped. The two consumer reports contain 24 expected observations; an
incomplete run is useful feedback, not a passing result.

### C. Technical review

Read [THREAT_MODEL.md](THREAT_MODEL.md), [COMPATIBILITY.md](COMPATIBILITY.md)
and [DISTRIBUTION_REVIEW.md](DISTRIBUTION_REVIEW.md). Identify the exact
source revision under review. Evaluate the documented trust boundaries,
bounded processing, exact-path exceptions, non-disclosing errors and
whether selected fixture data is preserved. If testing source changes,
use a disposable environment; do not confuse them with the published
alpha. The [beta gate](BETA_READINESS.md) remains open.

## Report useful evidence

For ordinary workflow feedback, use [pilot issue #1](https://github.com/FlyzDev/fixturekit/issues/1).
For non-sensitive technical findings use [review issue #2](https://github.com/FlyzDev/fixturekit/issues/2).
For suspected vulnerabilities, follow [SECURITY.md](SECURITY.md) and use
private reporting instead. Never post actual credentials, personal
identifiers, device diagnostics or private file paths.

A minimal report can contain:

- Evaluation A, B or C; exact version or source revision.
- OS, Python version and browser if relevant.
- Setup time, manual steps avoided, expected and observed behavior.
- Reproduction command and reviewed synthetic sample, if needed.
- Whether you would use it again, and the main reason.

An evaluation can be negative. Partial feedback is welcome. A first-party
rehearsal, a download or a star is not an independent pilot.
