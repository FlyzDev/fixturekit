# Alpha 9 candidate — unreleased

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
