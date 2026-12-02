# Changelog

## 0.1.0a10 (2026-12-02 UTC)

- Audit selected credential headers and cookie values in recognized HAR request/response records after the existing bounded JSON audit.
- Reject malformed recognized HAR containers and records; retain fixed, path-free findings and invalid-input diagnostics.
- Match supported pre-commit file extensions case-insensitively, without widening directory scope.
- Add source, installed-pytest and actual pre-commit regression coverage. No runtime dependencies or fixture schema changes.

Published as an immutable GitHub prerelease; PyPI publication pending. See [candidate acceptance](ALPHA10_CANDIDATE.md).

## 0.1.0a9 (2026-12-02)

- Compile validated enum choices into per-projection membership sets, avoiding repeated linear scans.
- Preserve the v1 fixture envelope, policy semantics, CLI contracts and dependency-free Core.
- Add large-enum and shared-rule regression coverage. Additional memory is used for membership sets.
- Bundle the reviewed multi-profile CI helper, deterministic starter exporter and optional Plugwise helper example in the source distribution. These examples are not installed Core commands.

Published on GitHub and PyPI. Alpha 8 remains unchanged. See [Alpha 9 acceptance](ALPHA9_CANDIDATE.md).

## 0.1.0a8 (2026-12-02)

- Reject special input files and final symlinks; check regular-file size before bounded reads.
- Bound JSON nesting, structural separators and numeric token lengths before or during parsing.
- Stream lexical audit lines and skip regexes whose necessary literal is absent.
- Traverse JSON audit one child path at a time, retaining existing node, depth and text budgets.
- Tighten the distribution inventory to require the new runtime module and regressions.

The file contract is deliberately stricter. See [compatibility](COMPATIBILITY.md)
and [candidate review](ALPHA8_CANDIDATE.md). Published on GitHub and PyPI.
Studio remains experimental checkout tooling; historical Alpha 7 reports
are not evidence for Alpha 8.

## 0.1.0a7 (2026-12-02)

Core changes since the released Alpha 6:

- Limit aggregate JSON audit text to 8,388,608 characters, counting each
  key and string value occurrence. Exceeding the budget is invalid input.
- Bound Tuya candidate serialization to 8 MiB of UTF-8 including the final
  newline, before file creation or returning an independent API result.
- Omit excluded Tuya fields before traversing their contents; audit the
  retained tree before deep copying. Preserve valid candidate formatting.
- Expand regression, resource, distribution-integrity and real pre-commit
  checks. These bounds are not complete memory or CPU isolation.

Experimental source-checkout examples (not part of the installed wheel):

- Add fixed climate and consumer compatibility scenarios, report collection,
  Unified Runner, offline Studio dashboards and a recorded public demo.
- Bound captured Unified Runner child stdout; add preflight, progress and
  incomplete-run diagnostics.
- Validate offline Studio on Linux, Windows and macOS. Full engine
  portability and independent evaluation remain open.

See [compatibility](COMPATIBILITY.md) and [beta readiness](BETA_READINESS.md).
Published on GitHub and PyPI; downloaded artifact hashes verified.

## 0.1.0a6 (2026-12-01)

- Detect nonempty username/password authorities in selected network and IoT URIs.
- Add installed pytest regression and verify mixed-event examples in the source distribution.
- This is a bounded heuristic, not a complete credential scanner.

## 0.1.0a5 (2026-12-01)

- Recognize normalized authToken keys in generic structural auditing.
- Add explicit optional_fields to object projection policies: absent fields are omitted, present fields must validate.
- Preserve required fields, strict typing and resource limits.
- Add a synthetic heterogeneous event-list example.

## 0.1.0a4 (2026-12-01)

- Add opt-in Kasa/Tapo pairing-field auditing for six exact JSON keys.
- Add opt-in PyISYox auditing of the exact SSL response field.
- Add bounded Plugwise XML auditing of nine documented placeholder fields.
- Include synthetic pilot examples and guides in source distributions.
- Retain generic checks, manual privacy review and upstream redactors.

New profiles are intentionally narrow; independent review is pending.

## 0.1.0a3 (2026-12-01)

- Bound projections to 200,000 emitted JSON values across all containers.
- Bound CLI serialized ASCII JSON output to 8 MiB including the logical newline; reject before writing.
- Add thirteen regression tests covering both limits.

These are defensive bounds, not complete memory or time isolation.

## 0.1.0a2 (2026-12-01)

- Add an opt-in Overkiz audit profile for selected serial, network and HomeKit setup states.
- Keep generic and Tuya auditing unchanged; MAC placeholder exceptions cannot waive Overkiz semantic checks.
- Add ten unit tests and one installed-plugin test for the new profile.
- Document narrowly scoped Tuya and Overkiz compatibility pilots.

The profile is not a complete Overkiz schema validator or a privacy guarantee.
Use upstream masking and manual review before sharing. Independent security
review is pending.

## 0.1.0a1 (2026-12-01)

Initial experimental alpha: local fixture projection, heuristic auditing,
Tuya diagnostics conversion, pytest and pre-commit integration.
