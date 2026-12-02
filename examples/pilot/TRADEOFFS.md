# Maintainer pilot tradeoffs — checkpoint 292

Decision: prioritize a Tuya contributor-side conversion experiment;
keep Overkiz and PyISYox as optional examples, not adoption targets.
This is a first-party prioritization, not feedback from maintainers.

## Comparison with small local alternatives

A narrow recursive state check matches the selected Overkiz profile
results in 6/6 synthetic cases (two values, three nesting levels).
A narrow recursive SSL-container check matches the selected PyISYox
results in 12/12 cases (four values, three nesting levels). Neither
local helper is a full audit or reproduces all profile semantics.
For these small tasks, a project-local assertion may have lower
maintenance cost than an additional test dependency. No measured
maintainer time savings or real-device relevance is established.

## Tuya: existing contributor workflow and complementary checks

At [72a24cb](https://github.com/home-assistant-libs/tuya-device-handlers/tree/72a24cb344e8ba2abb507f601d5fb48c72d64f51), README.md describes
manual extraction of the data object, deletion of three root keys,
and naming/writing a fixture. tests/test_fixtures.py also enforces
four masked alarm/camera datapoints. The current published Alpha 9
converter provides bounded reads, filename validation, exclusive
output creation, device_info normalization and an additional audit.
It does not cover all upstream datapoint-specific requirements.

The comparison uses an equivalent in-memory manual extraction and
executes the exact upstream validator body after removing only its
pytest parametrization decorator and supplying its two constants.
The upstream source digest is pinned. No upstream fixture data was
read; all 11 cases are authored synthetic inputs.

| Candidate case | Upstream validator | Alpha 9 audit | Alpha 9 conversion |
| --- | --- | --- | --- |
| Clean | Accept | Accept | Accept |
| Nonempty device_info | Accept | Reject | Normalize, accept |
| Synthetic password marker | Accept | Reject | Reject |
| Four unmasked alarm/camera codes | Reject (4/4) | Accept (4/4) | Accept (4/4) |
| Four explicitly redacted codes | Accept (4/4) | Accept (4/4) | Accept (4/4) |

The existing upstream checks are indispensable. Do not present a clean
FixtureKit audit or successful conversion as sufficient for Tuya fixture
acceptance. Keep actual project tests and manual review. No media or
real diagnostic content was used. This comparison does not establish a
vulnerability in the upstream project or any actual exposure.

Reproduce using reviewed tests/test_fixtures.py from the above commit,
with published Alpha 9 in a disposable Python 3.12 environment:

    python -I scripts/check_pilot_tradeoffs.py /path/to/reviewed-test_fixtures.py

All 29 comparative cases passed in Python 3.12.14. Next, evaluate a
separate contributor-side workflow that combines existing upstream
requirements and Alpha 9 conversion without modifying the released
Core or suggesting the upstream suite be replaced. Before a public
proposal, measure adoption friction and obtain maintainer interest.
