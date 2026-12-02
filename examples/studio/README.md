# FixtureKit Studio — local report viewer

The first Studio component renders the bundled Lab v1 JSON report as a
standalone HTML dashboard. It requires Python's standard library only.
There is no server, JavaScript, remote asset, or connection to Home Assistant.

## Run Studio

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

The dashboard summarizes all supplied runs and links to each detailed report.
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
