# FixtureKit Studio single-file offline application

Experimental Studio Offline P1 tools in a Python zip application.
Requires Python 3.9+; no extraction, installation or optional packages.

    python fixturekit-studio-offline-p1.pyz --help
    python fixturekit-studio-offline-p1.pyz demo --output-dir baseline
    python fixturekit-studio-offline-p1.pyz authored-demo --output-dir current
    python fixturekit-studio-offline-p1.pyz compare baseline current --format html --output comparison.html

The authored demo intentionally reports an execution error (exit 2)
and one mismatch. The completed collection remains available for
verification and comparison. It is not a new test run.

All other offline commands are available, including verification,
rendering, summaries and named history. Choose new output locations.
Live execution is excluded; use a trusted full source checkout for it.
Verify the distributed SHA-256 before running this executable archive.
This is a first-party experimental offline distribution, not a PyPI
package or a beta release. Apache-2.0; see the bundled LICENSE.
