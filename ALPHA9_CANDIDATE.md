# Alpha 9 candidate acceptance and publication history

**Published on GitHub and PyPI on 2026-12-02.** The original candidate
assessment below predates publication; its release gates and statements
about the then-current version are historical. See [release decision](RELEASE_DECISION.md)
and [current product status](PROJECT_STATUS.md) for the current state.
The exact public release verification is recorded in checkpoint 241 below.
Beta remains HOLD pending independent review.

## Original candidate assessment (before publication)

The published package remains 0.1.0a8. The candidate has a new version,
0.1.0a9, and only one runtime change since the Alpha 8 tag: compile
validated enum choices once per rule identity and projection call.
No new dependencies, public API or schema changes are intended.

The earlier candidate revision f040d489c5713a33715032a54486b66ee9f96d60
passed the five-platform source matrix (46930743183) and read-only
release-check (46930742462). Its downloaded wheel and sdist checksums
matched the retained manifest. Its metadata was still Alpha 8, so those
bytes must never be published. The separate installed-wheel resource
comparison in RESOURCE_MEASUREMENTS.md showed equivalent outputs and
a large speed improvement for the chosen synthetic workload, with
additional peak RSS. The versioned Alpha 9 candidate needs new evidence.

Source distribution scope includes the reviewed CI helper and synthetic
Plugwise helper example. Published Alpha 8 consumer locks, public ZIPs,
recorded reports and publication/rehearsal pins remain unchanged until
a separately authorized release and acceptance. No beta scope waiver.
Before publication, require exact candidate source and installed tests,
platform matrix, archive checks, real nested hook acceptance, verified
downloaded artifact hashes and a separate publication decision. Do not
move the Alpha 8 tag or replace any published files. Independent review
is still open; beta HOLD.

## Checkpoint 235: unpublished candidate audit boundary

Release-check 46931234098 built Alpha 9 and passed archive, source,
installed-wheel and real hook tests, but failed the complete advisory
assessment because pip-audit explicitly reported that 0.1.0a9 was
not found on PyPI. The downloaded raw report confirms pip 26.3 has
no known findings; Alpha 9 was not audited by that index.
The read-only candidate workflow now uses an exact Alpha 9 assessment:
only the exact not-found entry for the first-party candidate is
recognized as unpublished; all external inventory entries must have
complete coverage and zero findings. Any other skip or mismatched
inventory fails. The ordinary and publication assessments remain
strict and unchanged. This is not a security clearance for the
unpublished package. Four new regressions and five existing coverage
tests passed. A fresh candidate check is required before release.

## Checkpoint 236: exact candidate technical acceptance

Core technical GO for these exact retained bytes, not a rebuild.
Source revision 33f04e6a0abf74160ca6be573ce46a3d6f4d7ea9.
Release-check 46931422432 and source matrix 46931422776 passed.
Downloaded artifact 15631834167, verified both SHA256SUMS entries,
SOURCE_REVISION, distribution inventory (9 runtime and 57 required
source members), and all nine wheel runtime modules against Git.
Local extracted source 199/199; fresh installed wheel 19/19;
isolated installed version and enum smoke passed.
Downloaded audit evidence 15632133858 confirms pip 26.3 covered
with zero known findings; the unpublished candidate is explicitly
not covered by the public index. Offline replay and Pages passed;
optional comparison still running at inspection.

Exact hashes:

    f07ea7f6a5cf6985ecb8216639d7ede2c4ba840f50bb7f464ac13e8afc642288  iot_fixturekit-0.1.0a9-py3-none-any.whl
    124778e52b97cc28eb08735b3ad3a3375dd82961626afebf7330675d13578296  iot_fixturekit-0.1.0a9.tar.gz

Release creation and PyPI publication remain separate decisions.
Use the exact candidate revision for the tag and exact verified
artifact bytes, never this later documentation revision.
Existing published Alpha 8 remains unchanged. Beta HOLD.

## Checkpoint 237: GitHub prerelease and publication preparation

GitHub prerelease v0.1.0a9 created with the four exact accepted files.
Remote tag verified at 33f04e6a0abf74160ca6be573ce46a3d6f4d7ea9.
All four downloaded release assets matched the accepted CI files
byte-for-byte, including both archive digests. The optional comparison
workflow 46931422645 also passed. PyPI was still unpublished at
inspection. Publication and read-only rehearsal now pin Alpha 9 release
URLs and exact accepted hashes; protected environment and verification
steps are unchanged. Fresh read-only rehearsal required before
dispatching publication. Existing Alpha 8 release files unchanged.
Beta HOLD.

## Checkpoint 238: protected publication dispatched

Read-only rehearsal 46931881503 passed every verification step
at bf9c463090ddefd7dcd73db706d1e1b9fb8cd8c7. The protected PyPI
publication workflow 46931992736 was dispatched at that revision.
At dispatch inspection the run was queued; no successful publication
is claimed. The protected pypi environment is unchanged.
After completion, verify PyPI metadata, both exact artifact hashes,
a fresh hash-locked installation, and complete published advisory
coverage before migrating consumer pins or declaring publication.
Beta HOLD.

## Checkpoint 241: public release verified

Authorized environment approval followed by successful publication
46931992736 (2/2). PyPI project JSON reports 0.1.0a9. Downloaded
wheel (25,277 bytes) and sdist (176,337 bytes) from public file URLs;
both exactly match the accepted CI bytes and SHA256. Fresh no-cache,
hash-required, wheel-only public simple-index installation passed
on Python 3.12.14, including the 10,000-item enum smoke.
The version-specific JSON endpoint initially returned 404 despite
public project metadata and installation working. Strict assessment
of the original nested hook inventory now covers both published
Alpha 9 and pip 26.3, with zero known findings. No independent review
or beta approval implied. Use RELEASE_DECISION.md for current status.
