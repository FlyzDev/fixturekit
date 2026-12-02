# Three targeted maintainer evaluations (Alpha 9)

First-party, synthetic, optional evaluations as of 2026-12-02. The
projects are independent of FixtureKit; the results are not independent
adoption. No upstream issue, comment, PR, fixture capture or full suite run.
All three repositories were active and not archived when checked.

## Overkiz: structural post-obfuscation check

Source: [05269c8](https://github.com/iMicknl/python-overkiz-api/tree/05269c8edb4360474d018159ce7d857520b8902b), pyoverkiz/obfuscate.py and tests/test_obfuscate.py.
The prior pilot used the same upstream revision with Alpha 1. This new
Alpha 9 experiment adds a deliberately nested array around a synthetic
core:SerialNumber state. An ordinary list is masked; the nested list
remains unchanged, generic audit is clean, and the opt-in overkiz profile
returns overkiz-unmasked-state. Numeric behavior is preserved.

**Suggested maintainer trial:** add one post-obfuscation assertion with
an authored nested-array case only if the shape matters to the project.
Do not assume the shape occurs in real Overkiz responses. Keep current
redactor tests. The profile covers selected states, not all upstream
obfuscation rules; compare false positives before considering adoption.

## PyISYox: structural check alongside existing fixture lint

Source: [30b876c](https://github.com/shbatm/pyisyox/tree/30b876ced6ddb0a765b04756391eec0f04437b3a), pyisyox/redactor.py and tests/test_fixture_anonymization.py.
Existing lexical fixture tests check JWT, MAC and email. This evaluation
extracts only their three regex declarations and exercises them on an
authored JSON object containing a harmless marker in an ssl container.
None match; generic audit is clean; opt-in pyisyox audit returns
pyisyox-unmasked-ssl. Actual upstream redaction removes the finding
and preserves the synthetic numeric state. No upstream capture files
were downloaded or examined.

**Suggested maintainer trial:** add a structural assertion to one
synthetic parsed JSON regression, not a replacement for lexical checks
on all fixtures. Do not assume the rule inspects serialized response
bodies or every sensitive field. Compare an explicit project-local
assertion against the dependency; a simpler assertion may be preferable.

## Tuya Device Handlers: updated fixture loader compatibility

Source: [72a24cb](https://github.com/home-assistant-libs/tuya-device-handlers/tree/72a24cb344e8ba2abb507f601d5fb48c72d64f51), tests/__init__.py.
This revision is newer than the historical Alpha 1 loader evaluation.
Using actual CustomerDevice and create_device with a synthetic local
plug, conversion drops the root id, preserves null local_strategy and
a JSON datapoint. The current loader normalizes the local strategy to
an empty dict, preserves switch state, and serializes the JSON value.
Both conversion and audit pass. This is not device validation.

**Suggested maintainer trial:** convert one authored synthetic diagnostic
and feed the resulting reviewed candidate to the existing test loader.
Compare with manual extraction; do not add FixtureKit to the runtime.

## Reproduce the first-party rehearsal

The script scripts/check_maintainer_pilots.py requires reviewed copies
of these exact source files in a separate directory, under fixed names:

| Name | Upstream file at revision above |
| --- | --- |
| overkiz.py | pyoverkiz/obfuscate.py |
| pyisyox.py | pyisyox/redactor.py |
| pyisyox-tests.py | tests/test_fixture_anonymization.py |
| tuya-loader.py | tests/__init__.py |

The script checks the SHA-256 of each source before loading or parsing.
Review all fetched source before execution. Use a disposable Python
3.12 environment with published iot-fixturekit==0.1.0a9,
tuya-device-sharing-sdk==0.2.15 and cryptography==51.0.0 (explicitly
required by upstream development configuration because the SDK omits
it from its dependencies). Transitive dependencies were resolved for
this local test, not hash-locked or independently audited. The script
uses a temporary synthetic fixture directory and mocks normal socket
connect and DNS paths, not a comprehensive network sandbox.

    python -I scripts/check_maintainer_pilots.py /path/to/reviewed-sources

All three checks passed in Python 3.12.14. No automatic outreach is
planned or performed. Review project contribution policies and obtain
maintainer interest before any upstream proposal. Overkiz AGENTS.md
and Tuya contribution guide were inspected; no upstream files modified.

See [comparison with local alternatives](TRADEOFFS.md) for the subsequent 29-case evaluation and Tuya priority decision.

## Issue-inspired ENUM trial (checkpoints 339–340)

[Tuya issue 838](https://github.com/home-assistant-libs/tuya-device-handlers/issues/838)
reports a vacuum status absent from its declared ENUM range. A
collaborator explicitly requires actual device diagnostics and observed
values for a quirk contribution. We used only an authored synthetic
DemoVacuum01 diagnostic, with the reported status chargecompleted and
declared range standby/sleep/charging. Published Alpha 9 and the
contributor helper preserved the mismatch without correcting it.
The pinned upstream create_device loader accepted the candidate.
README-equivalent manual extraction produced byte-identical output
(SHA-256 80c2eb5f7364c4bd35cb46a81d200c13b600dbbe1e9ef12872c34ea06b0065f1).
Thus the helper does not provide additional ENUM repair or a measurable
workflow advantage for this clean example. Its separate audit/masking
and exclusive-write checks remain the previously documented benefits.

No actual diagnostics, confirmed datapoint ID, complete real device
range, quirk implementation, device validation or independent review.
Do not submit this synthetic fixture as device evidence. No upstream
contact or PR. Further issue-inspired trials require a distinct
workflow question rather than repeating this equivalence check.
