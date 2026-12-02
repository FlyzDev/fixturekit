# Compatibility and migration contract

FixtureKit is alpha software. This document describes current behavior
and intended change discipline, not a stable 1.0 compatibility promise.

## Core package

The published package is `iot-fixturekit==0.1.0a9` (Python 3.9+).
Alpha 9 changes enum membership implementation,
not the public fixture envelope, rule syntax, CLI contract or dependencies.
Core public entry points are `FixtureError`, `project(value, rule)` and
`build_fixture(value, policy, profile=...)` from `iot_fixturekit`.
The last returns the v1 envelope with exactly `schema_version`, `profile`
and `data`. Projection rules are currently unversioned objects: object
fields/optional_fields, arrays with items/max_items, enum, boolean,
integer and number. Unknown rule keys are rejected; unknown input object
fields are omitted. Selected optional fields are validated if present.
There are no implicit defaults or coercions.

The separate placeholder policy uses `version: 1` and `placeholders`;
it is not a projection policy or fixture envelope. Audit findings are
rule/line pairs. New detection rules may change whether a fixture passes
an audit, even without a schema change; do not treat a previous clean
result as permanent clearance.

## Unreleased HAR structural audit

The development branch adds two fixed rule IDs, `har-sensitive-header`
and `har-unmasked-cookie`, at structural line 0 for files with a
case-insensitive .har extension. The existing generic JSON audit runs
first. Present recognized entries, request/response containers, and
header/cookie lists must have the expected container types; malformed
recognized shapes or record names fail with exit 2. Selected header
and cookie values that are missing, non-string or not exact masks
produce findings (exit 1 unless another invalid input takes precedence).
Files without a recognized log.entries path retain ordinary JSON
auditing, not full HAR validation. Generic .json files, the Python
audit_json API and the placeholder-policy format do not gain HAR
semantics. The new findings cannot be exempted by the MAC-only policy.
Existing published Alpha 9 behavior is unchanged.

## CLI contracts

| Command | Exit 0 | Exit 1 | Exit 2 |
| --- | --- | --- | --- |
| iot-fixturekit | JSON fixture emitted | Not used for normal validation | Rejected input/policy or output limit; no fixture |
| iot-fixture-audit | All inputs have no known findings | Findings and no invalid input | Invalid policy or at least one invalid/unreadable input |
| iot-fixture-tuya | Candidate written; manual review required | Audit rejected candidate | Invalid input or unwritable destination |
| Studio render_report | HTML rendered, even if report says fail/error | Not used for normal validation | Invalid report or rendering input |
| Studio collect_reports / run_all / run_studio | All selected reports pass | Failure without execution error | Execution/report/collection error or error report |

Audit produces one JSON line per processed file with file_index and
findings or error; an invalid placeholder policy stops processing.
Projection uses stdout for the fixture, stderr for its fixed rejection
diagnostic. Tuya prints candidate-written on stdout, and rejection/error
on stderr. Studio run_all progress goes to stderr; --quiet suppresses
progress, not diagnostics. --check emits prerequisite JSON, not a run.
Argparse usage errors return 2. Interrupts, broken pipes, filesystem
failures and unexpected runtime errors are not a guaranteed normal
reporting path.

The pytest callable iot_fixture_check uses the same audit and reports
rule IDs on findings. The pre-commit hook selects fixture/golden files
by its configured patterns; it does not audit every repository file.

## Experimental Studio source-checkout formats

Studio is not installed by the alpha wheel. The four default identities
are climate-recovery, climate-frozen, cosa and kasa-energy. The optional
network scope adds a distinct network-chaos v1 report with three fixed
case IDs and pass/fail/error outcomes. The separate kasa-network scope
uses the same envelope with five fixed Kasa transport case IDs. The separate ha-network scope uses the same envelope with three fixed
Home Assistant coordinator case IDs. These opt-in scopes are not included
in all or demo. The Lab v1
schema has scenario/status/stages; Cosa compatibility v1 has consumer,
revision, status, summary and cases; Kasa energy v1 uses version instead
of revision and normalization outcomes instead of parser outcomes.
Each has schema_version 1; these are distinct schemas, not interchangeable
records. Valid failure/error reports remain useful. Expected rejection
or conversion error can be a successful compatibility observation.
A schema-valid report is not proof of genuine execution.

Collection manifest v1 records scope, overall status, totals, ordered
reports, and generated-file lengths and SHA-256. Unified execution v1
records scope, status, per-identity results and collection_complete.
An incomplete execution may have no collection. Treat an absent or
incomplete manifest as incomplete evidence. The prerelease execution
summary has already gained fixed diagnostic reasons without changing
its schema version; do not use exact field equality across alpha revisions.
Use matched source-checkout tooling and reports for the current experiments.

## Migration discipline

- Pin package versions and, for Studio, source revisions in reproducible
  workflows. Preserve original reports; never overwrite previous evidence.
- Before incompatible changes, document the affected contract and example
  migration. For established versioned data formats, introduce a new
  schema version and explicit reader support rather than silently
  reinterpreting a prior version. Reject unsupported versions by default.
- Review changes to detection rules, policy bounds, fixed case catalogs
  and CLI exit semantics as behavior changes. Add regression tests.
- Use explicit conversion and manual review if a policy or fixture needs
  migration. There is no general automatic migration utility yet.
- Stable compatibility and deprecation guarantees will be defined before
  1.0; no such guarantee is implied for this alpha.

See BETA_READINESS.md for the release decision and THREAT_MODEL.md for
trust and resource boundaries.

Alpha 7 adds an aggregate JSON audit text budget of 8,388,608
characters, counting keys and string value occurrences, including repeated
references. This is stricter than the Alpha 6 library's per-string
limit. Exceeding it is an invalid input, not a clean audit. This change is included in Alpha 7.

Alpha 7 also bounds Tuya candidate UTF-8 serialization to 8 MiB
including the final newline, for API and CLI callers. Over-limit candidates
are rejected before file creation; CLI exit 2. Valid candidate formatting
and independent API output are preserved. The Unified Runner bounds captured
child stdout to 64 KiB; over-limit results record child-output-limit and
read failures record child-output-read-failed. Neither produces a valid
report or overall pass. The runner remains source-checkout tooling.

The opt-in extended scope collects the seven existing report identities
(47 checks); it does not change the default all scope or demo.

## Alpha 8 Core file-input hardening

Current source rejects non-regular input files and final symbolic
links across JSON projection/policy, audit and Tuya conversion.
This also applies to the pytest adapter and audit-backed hooks.
Use a regular local file rather than a FIFO, device, directory or
final symlink. Existing fixed CLI invalid-input diagnostics and
exit 2 are preserved; valid regular-file inputs retain their format.
The 8 MiB input limit is unchanged. This is a deliberate tightening
of the file contract in unreleased source, not behavior guaranteed
by the published 0.1.0a7 wheel. Parent-path isolation and complete
race resistance are not promised.

Unreleased JSON file input additionally limits container nesting to
160, structural comma/colon occurrences outside strings to 400,000,
integers to 4,300 digits excluding sign and floating-point tokens
to 4,300 characters. More restrictive runtime integer settings may
still reject shorter tokens. These parsing limits also cover ignored
input branches and policies; stricter existing audit and projection
limits remain. UTF-8/16/32 and ordinary valid input formatting are
unchanged. These limits do not apply retroactively to already-parsed
Python API values or the published Alpha 7 release.
