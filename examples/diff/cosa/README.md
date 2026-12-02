# Cosa parser comparison pilot

This optional experiment uses the actual Cosa read-only endpoint parser,
the consumer's synthetic fixture and its existing projection policy.
No HTTP requests, real devices, credentials or production configuration
are involved. The parser is unmodified.

The comparison deliberately separates three observations: DeepDiff category
counts, parser acceptance, and FixtureKit projection-policy acceptance.

| Synthetic mutation | Diff category | Parser | Projection |
| --- | --- | --- | --- |
| Temperature 21.2 to 22.2 | Value change | Accept | Accept |
| Humidity 45 to 45.0 | Type change | Accept | Accept |
| Temperature to string | Type change | Reject | Reject |
| Temperature to boolean | Type change | Reject | Reject |
| Remove temperature | Removed field | Reject | Reject |
| Remove humidity | Removed field | Accept | Reject |
| Humidity to null | Type change | Accept | Reject |
| Unrecognized string mode | Value change | Accept | Reject |
| Mode to integer | Type change | Reject | Reject |
| Different endpoint ID | Value change | Reject | Reject |
| Temperature outside fixture bounds | Value change | Accept | Reject |
| Add unknown field | Added field | Accept | Omit field |

These are observed behaviors for one pinned consumer and policy, not
a general compatibility score. For example, an integer-to-float change
is harmless here, whereas a changed endpoint identity is rejected even
without a type change. A stricter fixture policy does not establish a
parser defect, and parser acceptance does not establish safe device
behavior. No physical writes are tested.

## Reproduce

Use a disposable environment with Python 3.14 (at least 3.14.2) and Git. From the
FixtureKit checkout, clone the public consumer into a new directory:

    git clone https://github.com/FlyzDev/cosa-ha.git cosa-comparison-upstream
    git -C cosa-comparison-upstream checkout --detach 31f009a26f9fb556cd7de8e6a3b1716c8e1334a3

Check the exact revision before running. Install the optional dependencies
in the disposable environment:

    python -m pip install -r examples/diff/requirements.txt homeassistant==2026.11.3

On a POSIX shell, run from the FixtureKit repository root:

    PYTHONPATH="$PWD:$PWD/cosa-comparison-upstream" python -m unittest discover -s examples/diff/cosa -v

The local pilot was verified using the existing Python 3.14.7 lab
environment with Home Assistant 2026.9.0, DeepDiff 9.2.1 and released
FixtureKit 0.1.0a8. The hosted workflow targets Python 3.14 and the
consumer's replay Home Assistant version; hosted verification is separate.
The consumer source is not vendored. Cosa is Apache-2.0.

## Generate a compatibility report

Using the same pinned clean consumer checkout and optional dependencies:

    PYTHONPATH="$PWD:$PWD/cosa-comparison-upstream" python -m examples.diff.cosa.compatibility > compatibility.json

The version-1 report records the consumer revision, twelve fixed case IDs,
difference-category counts, observed parser and projection outcomes, and
whether each case matched the reviewed expectation. A rejected input can
be an expected successful test. The overall status is about observed versus
expected behavior, not compatibility of every possible device payload.

Exit codes: 0 all cases matched; 1 observed mismatch (report emitted);
2 incomplete execution (no JSON emitted, fixed diagnostic on stderr).
The checkout must be clean and at the pinned revision. No arbitrary
mutation descriptions, parser plugins or external inputs are accepted.
The report excludes raw values, input paths, exception text and credentials.
The clean-checkout guard and report are not source authentication or a
privacy guarantee. Use a fresh output filename; shell redirection itself
can overwrite a file.

The existing parser tests remain independent of this report producer.

Render this completed report in the standard-library-only
[Studio viewer](../../studio/README.md#view-compatibility-observations).
The viewer can also combine it with the climate Lab reports.

## Scenario runner consumer test

The same pinned consumer and optional environment now exercise the shared
scenario runner through the actual `api.parse_endpoint` function:

    PYTHONPATH="$PWD:$PWD/cosa-comparison-upstream" python -m unittest discover -s examples/diff/cosa -p test_scenario_consumer.py -v

A trusted test callback adapts the synthetic climate response to the existing
reviewed Cosa fixture and policy, audits the projection, then calls the real
parser. Four observations cover a 31-second virtual sequence, including
integer-to-float normalization on recovery. Negative controls detect an
incorrect recovery expectation and an intentionally stale snapshot; the
consumer's narrower temperature policy still rejects out-of-range values.
The callback maps synthetic 503 responses to unavailable; this does not test
Cosa's actual transport, coordinator cache or received_at clock. The real
parser's wall-clock timestamp is not asserted. No hardware, HTTP or credentials
are used. The existing comparison job discovers these tests automatically.
The released Scenario Preview P1 archive is unchanged.

The coordinator scenario additionally invokes the actual `CosaCoordinator`
with an in-memory API boundary. Successful responses are projected and parsed,
then the snapshot's `received_at` is set from the replay clock. Failed responses
raise `CosaTransientError`. The real coordinator determines availability and
retains the last accepted snapshot until its default 120-second freshness
boundary. Six observations test initial failure, first success, freshness at
119999 ms, expiry at 120000 ms, prolonged outage and recovery. The test also
checks failure counters and that failed polls never advance last success.
Incorrect expiry expectations are a regression failure. No real HTTP, polling
scheduler, HA entity lifecycle or wall-clock simulation is involved.
