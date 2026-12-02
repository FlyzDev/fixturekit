# Alpha 8 candidate acceptance and publication history

The original candidate assessment below predates publication.
Alpha 8 is now published; see RELEASE_DECISION.md for the current
status. Alpha 7 artifacts and tag remain immutable.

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

## Final candidate acceptance — checkpoint 158

Technical alpha release decision: GO for the exact checked artifacts,
not for a rebuild from a later documentation commit.

- Candidate source: a631a6d9f47b27a8def1c6e4beca60a83cc57a8f
- Read-only candidate run: https://github.com/FlyzDev/fixturekit/actions/runs/46881372951
- Supported Core matrix: https://github.com/FlyzDev/fixturekit/actions/runs/46881371697 (five jobs passed)
- Optional comparison, offline replay and Pages checks passed.
- Actual hook consumer checks 4/4 passed on the candidate revision.
- Downloaded checked-release-candidate artifact locally; verified
  SOURCE_REVISION, both SHA256SUMS entries, nine runtime module bytes
  against the exact Git revision, distribution contents, extracted
  source tests 197/197 and clean installed wheel tests 19/19.
- SHA-256:

```text
34c47a53d4d35b8614db7ab9f4af8c180c9fc3f9f588f2e9c3c30e6f2b2293ab  iot_fixturekit-0.1.0a8-py3-none-any.whl
a2fa4dcff0d1f59453a21b250da0c6a6148ffc12852ef9dc5ec58e64de9b3b23  iot_fixturekit-0.1.0a8.tar.gz
```

The retained CI artifact expires after seven days. The verified
local copy is retained separately. Do not substitute a rebuilt
package or use this documentation revision as the candidate tag.
Release metadata and documentation in the checked archives reflect
the source at build time, not this later acceptance record.

Publication is a separate operation: create the prerelease/tag at the
exact candidate revision, attach the checked bytes, verify downloads,
and use a manually approved hash-pinned Alpha 8 publication workflow.
The existing Alpha 7 publication workflow still targets Alpha 7.
No tag, release, publication or dependency-pin promotion was performed
during this assessment. The independent review and Climate advisory
gates remain open; beta HOLD.

## Publication completed — checkpoint 161

GitHub prerelease v0.1.0a8 points to the accepted revision a631a6d.
All four downloaded release files matched the retained CI bytes.
The authorized pypi environment review was approved through the
repository account without changing protection rules. Publication
run 46882044063 passed; PyPI metadata and both downloaded files
matched the exact approved hashes. Fresh hash-pinned public-index
installation on Python 3.9.6 and the synthetic conversion/re-audit
passed. No prior release was replaced.
