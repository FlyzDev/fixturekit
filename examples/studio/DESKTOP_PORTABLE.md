# FixtureKit Studio Desktop P2

Experimental single-file Python application, with the offline P1 tools
and an optional Tk desktop workspace. Python 3.9+ is required; the
desktop additionally requires a working Tk installation and display.

Verify the SHA-256 of the downloaded executable archive before running.

    python fixturekit-studio-desktop-p2.pyz desktop

Choose Create demo workspace, then choose an existing parent folder.
Studio creates a new workspace containing a historical synthetic
collection and an intentionally authored non-passing collection.
These are not new test runs. Use the snapshot history to select
baseline/current, inspect or compare them, and export new HTML or
Markdown files. Existing output locations are never overwritten.

    python fixturekit-studio-desktop-p2.pyz --help
    python fixturekit-studio-desktop-p2.pyz demo --output-dir baseline

The offline CLI remains available without Tk. The authored-demo
command intentionally returns exit 2 and retains the complete
collection. No live execution, network service, or installation
of third-party Python packages. P1 distributions and the published
Core wheel remain separate and unchanged. Apache-2.0, see LICENSE.
