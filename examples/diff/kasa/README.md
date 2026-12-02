# python-kasa energy representation comparison

This optional synthetic pilot exercises the actual EmeterStatus getters
from separately installed python-kasa 0.13.0 (GPL-3.0-or-later). The
installed emeterstatus.py matched the previously reviewed source at
84eacf432ef809d36e6184cbc292697daa89f193 byte for byte in the local trial.
No upstream source is copied, bundled or distributed by this example.
No device discovery, network requests or physical device commands occur.

The test distinguishes raw structural changes, getter outcomes and
projection of normalized measurements using a synthetic strict numeric
policy. A normalized result may contain missing values or numbers outside
that policy; it is not a safety or full integration compatibility verdict.
An invalid result means a getter returned a nonnumeric value rather than
the library itself rejecting it. An error means conversion raised.

| Mutation | Raw difference | Getter outcome | Synthetic projection |
| --- | --- | --- | --- |
| Legacy units to milli-units | 4 added, 4 removed | Same measurements | Accept |
| Legacy power changes | 1 value | Changed measurement | Accept |
| Scaled power changes | 1 value | Changed measurement | Accept |
| Float voltage to integer | 1 type | Equivalent numeric value | Accept |
| Missing current | 1 removed | Current absent | Reject |
| Null scaled current | 1 type | Current absent | Reject |
| Legacy string power | 1 type | Invalid returned value | Not attempted |
| Scaled string power | 1 type | Conversion error | Not attempted |
| Legacy boolean power | 1 type | Invalid returned value | Not attempted |
| Negative power | 1 value | Numeric result | Reject |
| Unknown extra field | 1 added | Same measurements | Accept |
| Both unit representations | 1 added | Direct key takes precedence | Accept |

The projection policy belongs to this experiment, not python-kasa.
These synthetic ranges are not device-specific specifications. The
conflicting-unit case documents precedence, not an assertion that the
result is correct or safe. The test covers the energy getter seam only,
not the transport, other device modules, or actual firmware updates.

## Reproduce

In a disposable Python 3.13 virtual environment from the repository root:

    python -m pip install -r examples/diff/requirements.txt python-kasa==0.13.0
    python -m unittest discover -s examples/diff/kasa -v

Direct optional dependencies are pinned; the full transitive environment
is not locked. The FixtureKit core has no new dependencies. Consumer
code is installed separately under its own license; no integration
or upstream endorsement is implied.

## Compatibility matrix

With the same pinned optional environment, generate a version-1 report:

    python -m examples.diff.kasa.compatibility > kasa-compatibility.json
    python examples/studio/render_report.py kasa-compatibility.json > kasa-compatibility.html

The report preserves normalization outcomes (normalized, invalid, error)
and policy outcomes (accept, reject, filtered, not-run). Invalid output or
a conversion error must not proceed to projection. The report carries
only fixed case IDs, difference counts, outcome labels and expectation
matches, not measurements or exception details. Exit 0 means all reviewed
expectations matched, 1 means an observed mismatch, and 2 means execution
was incomplete without a JSON report. The consumer is pinned by installed
package version, not by an authenticated source attestation.

Cosa and Kasa reports can be combined with the same offline Studio viewer.
