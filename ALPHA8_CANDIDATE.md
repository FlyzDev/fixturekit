# Alpha 8 candidate — not published

The main source version is 0.1.0a8 for local/hosted candidate
verification only. The public release remains 0.1.0a7. Its immutable
tag, artifacts, hashes and publication workflow are unchanged.

Candidate scope: Core local-file hardening, JSON parser limits,
streaming lexical audit and bounded JSON audit traversal. No new
runtime dependencies, profiles or schema version. File inputs are
intentionally stricter; see COMPATIBILITY.md and THREAT_MODEL.md.
The existing Studio requirements and recorded reports remain pinned
to the public Alpha 7. This candidate is not beta; Pillow and
independent acceptance gates remain open.

Acceptance requires clean source and installed wheel checks,
distribution integrity, repeatable local builds, real pre-commit
consumer verification, supported Core matrix and read-only release
candidate CI. A successful candidate check is not authorization to
publish or move an existing release tag.

## Local preparation results

Two clean source copies built with Python 3.12, build 1.6.1,
setuptools 84.2.1 and wheel 0.48.0, fixed epoch and normalized sdist,
produced matching artifact bytes. Distribution inventory (9 runtime
modules, 41 required source members), wheel RECORD, source/wheel
runtime equality and strict Twine checks passed. Extracted source
197/197 tests, fresh installed wheel 19/19 integration tests, and
pre-commit manifest validation passed. Metadata version 0.1.0a8;
only optional pytest extra, no mandatory runtime dependencies.
These measurements precede this documentation commit; final
revision-specific candidate checks remain required.

## Hosted acceptance at d276a67

Read-only release check 46881137578 passed distribution verification,
197 source tests, 19 installed integration tests, actual pre-commit
consumer checks (4/4) and checksum recording. Core platform matrix
46881136426 passed all five Python/OS jobs. Hosted checksums for that
revision are available in the run log. That workflow did not retain the
distribution bytes, so they cannot be retrieved for local byte
verification. The updated read-only workflow retains the exact checked
wheel and normalized sdist, SHA256SUMS and SOURCE_REVISION for seven
days. No publication credentials or release creation are involved.
A fresh check of the resulting revision is required before choosing
release bytes. Published Alpha 7 and the beta HOLD are unchanged.
