# FixtureKit Studio — local report viewer

The first Studio component renders the bundled Lab v1 JSON report as a
standalone HTML dashboard. It requires Python's standard library only.
There is no server, JavaScript, remote asset, or connection to Home Assistant.

From the repository root, run the [Lab](../scenario/README.md) and save its
JSON output to a new file:

    uv run --no-project --python 3.14 --with-requirements examples/scenario/requirements-lab.txt python examples/scenario/run_lab.py > lab-report.json

The Lab exit status indicates success or failure. Even a failing Lab can
produce a useful report. Render it separately:

    python3 examples/studio/render_report.py lab-report.json > lab-report.html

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

The viewer accepts only the current synthetic climate-recovery and climate-frozen schemas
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
