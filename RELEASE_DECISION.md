# Next release decision — 2026-12-02

Published baseline: iot-fixturekit 0.1.0a6, tag v0.1.0a6, source
10adaaf. The current main branch has unpublished Core changes and
experimental source-only Studio tooling. The [changelog](CHANGELOG.md)
distinguishes them. No replacement of previously published files.

## Scope and decision

- A future incremental alpha is a possible way to deliver the two Core
  resource-hardening changes without implying beta readiness.
- Such an alpha would need a new version, a fresh versioned build,
  full candidate checks, explicit publication approval and verification
  of the actual published bytes. The isolated release/0.1.0a7-candidate branch assigns 0.1.0a7 for verification only.
- Studio remains separate from the installed Core. Its optional engines
  currently exercise the released Alpha 6 in their pinned environments;
  their passing results do not establish compatibility with the changed
  Core candidate.
- Beta remains HOLD under [BETA_READINESS.md](BETA_READINESS.md).
  Independent review, visual acceptance, broader threat-model review
  and the remaining roadmap criteria have not been completed.

## Candidate rehearsal

The current source can be built with the existing candidate workflow,
which is read-only and never publishes. The earlier main-branch rehearsal archives carried 0.1.0a6 metadata
and must not be uploaded or substituted for the release. The separate
0.1.0a7 candidate is not published.
Required checks: archive inventory and RECORD, wheel/source consistency,
Twine, extracted-source tests, installed-wheel tests, real pre-commit
and representative synthetic examples. Evidence must name the tested
commit. Do not confuse a successful rehearsal with approval to publish.

## Next actionable decision

Verify the versioned candidate and its installed consumer behavior.
Publication remains gated on explicit approval. Do not
keep expanding the product merely to increase test counts. Collect
genuine workflow feedback through the existing review guide; no
independent adoption or security certification is claimed.
