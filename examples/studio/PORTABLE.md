# FixtureKit Studio portable offline tools

Experimental source-derived Studio snapshot. Python 3.9+ only; no
installation, third-party Python packages or Home Assistant required.

Extract the ZIP into a new trusted directory, open a terminal there:

    python -m examples.studio --help
    python -m examples.studio demo --output-dir studio-demo-local
    python -m examples.studio verify studio-demo-local
    python -m examples.studio summary studio-demo-local

Open studio-demo-local/dashboard.html in your browser. The demo consists
of historical synthetic observations, not new test execution.

Compare the bundled historical and authored collections:

    python -m examples.studio compare docs/studio-demo docs/studio-attention-demo --format html --output comparison.html

The authored collection intentionally includes an execution error and a
mismatch. It is not evidence of a real regression.

The portable commands also support individual report rendering, named
local history and GitHub Actions summaries. Use COMMAND --help for options.
Keep history and output in new, trusted local directories. Review names
and summaries before sharing. Exact verification requires compatible
viewer bytes. This is not a sandbox or a provenance attestation.

Live execution and prerequisite checking are deliberately excluded.
For live synthetic tests, use the full trusted source checkout:

https://github.com/FlyzDev/fixturekit/tree/main/examples/studio

The published iot-fixturekit Alpha 9 Core wheel is separate and unchanged.
This archive is a first-party experimental offline Studio distribution,
not a beta release or a PyPI package. Apache-2.0; see LICENSE.
