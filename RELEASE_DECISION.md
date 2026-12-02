# Release decision — 2026-12-02

## Alpha 10 publication (2026-12-02 UTC)

Alpha 10 is published on [GitHub](https://github.com/FlyzDev/fixturekit/releases/tag/v0.1.0a10)
and [PyPI](https://pypi.org/project/iot-fixturekit/0.1.0a10/). GitHub
confirms immutable release and tag 382dab331369102a706bba95b1e22ebd278c2427.
Protected publication 46972948295 passed both jobs after authorized approval.
Both public PyPI artifacts are byte-identical to the accepted release-check
46972161895 files. Fresh hash-pinned public-index installation passed after
initial index propagation delay; downloaded wheel HAR smoke also passed.
Core acceptance: 213 source tests, 21 installed integration tests, five
platform jobs and 10 actual hook cases. Candidate external advisory checks
had zero known affected packages; post-publication full hook advisory
assessment covered both iot-fixturekit 0.1.0a10 and pip 26.3 with zero
known findings (checkpoint 365). This is not a security certification.
Historical consumer locks and downloads remain pinned until deliberately
migrated. Beta HOLD; independent review open.

## Historical Alpha 9 decision

Alpha 9 is published on [GitHub](https://github.com/FlyzDev/fixturekit/releases/tag/v0.1.0a9)
and [PyPI](https://pypi.org/project/iot-fixturekit/). The immutable
tag points to 33f04e6a0abf74160ca6be573ce46a3d6f4d7ea9.
Protected publication 46931992736 passed both jobs after authorized
environment approval. Both PyPI file bytes match the accepted GitHub
assets. Fresh no-cache hash-pinned installation from the public simple
index on Python 3.12.14 and a 10,000-item enum projection passed.
The project JSON listed Alpha 9; the version-specific JSON endpoint
still returned 404 at initial inspection. Complete advisory assessment
of the two recorded hook packages (Alpha 9 and pip 26.3) passed with
zero known findings. This is not a security certification.

Core technical acceptance: 199 source tests, 19 installed integration
tests, five platform jobs and actual nested hook checks. Only enum
membership preparation changed in runtime source; no mandatory
dependency or fixture schema change. Existing Alpha 8 artifacts
remain immutable. Historical consumer locks and portable ZIPs remain
Alpha 8 until deliberately migrated. Beta HOLD; independent review open.

## Future publication procedure (checkpoint 334)

The historical Alpha 1–9 assets are preserved by policy, not by
GitHub immutable-release enforcement. Active ruleset 28600832 now
protects version tags, and immutable releases are enabled for future
publications. Do not move existing tags or replace published files.

For the next genuinely approved candidate:

1. Record the exact new version, reviewed source revision, required
   acceptance results and artifact hashes. Do not reuse Alpha 9.
2. Create the new version tag at that reviewed revision and prepare
   a draft GitHub prerelease. Attach the accepted wheel, source
   archive, SHA256SUMS and SOURCE_REVISION before publication.
3. Download the draft assets using authorized access and verify their
   exact bytes, expected inventory and source revision. Stop on any
   mismatch; do not publish incomplete drafts.
4. Publish the verified draft only after the release decision.
   Verify the resulting immutable flag, tag target and public asset
   hashes. A correction after publication requires a new version.
5. Update the protected PyPI workflow to the new candidate version,
   exact hashes and matching read-only rehearsal. Preserve the
   environment approval and trusted-publishing boundaries; obtain
   approval before publication. Verify the public PyPI bytes afterward.

This procedure was exercised for the immutable Alpha 10 release.
The current publication workflow is pinned to already-published
Alpha 10; do not dispatch it again. No new release is authorized by
this document. Beta remains HOLD.

## Historical Alpha 8 decision

Alpha 8 is published on [GitHub](https://github.com/FlyzDev/fixturekit/releases/tag/v0.1.0a8)
and [PyPI](https://pypi.org/project/iot-fixturekit/0.1.0a8/).
The immutable tag points to a631a6d9f47b27a8def1c6e4beca60a83cc57a8f.
The protected [publication workflow](https://github.com/FlyzDev/fixturekit/actions/runs/46882044063)
passed after authorized environment approval. Both downloaded PyPI
distribution hashes match the accepted CI bytes. Fresh hash-pinned
installation from the public index succeeded on Python 3.9.6; the
downloaded wheel passed synthetic Tuya conversion and re-audit.
The initially stale simple index subsequently served Alpha 8.

Alpha 8 hardens file and JSON input boundaries and reduces audit
resource use without adding mandatory dependencies. The exact
candidate passed 197 Core tests, 19 installed-wheel tests, four
hook consumer checks and five hosted platform jobs. The archive
retains some pre-publication documentation; use the current
[Quickstart](QUICKSTART.md). Do not move the tag or replace files.
Studio remains experimental source-checkout tooling; the public demos
now contain verified historical Alpha 8 observations.

**Beta remains HOLD.** The historical Climate Pillow advisory was
remediated with the official HA harness and Pillow 13.0.0. Independent
review remains open; the TP-Link pilot is pre-release HA only. See
[BETA_WORKLIST.md](BETA_WORKLIST.md) for current gates. No independent
adoption is inferred.

## Historical Alpha 7 decision

Alpha 7 is published on [GitHub](https://github.com/FlyzDev/fixturekit/releases/tag/v0.1.0a7)
and [PyPI](https://pypi.org/project/iot-fixturekit/0.1.0a7/).
The immutable release tag points to c919b8e5651d73d7b2082d1f3d451b63cbe31b92.
The protected [publication workflow](https://github.com/FlyzDev/fixturekit/actions/runs/46848097726)
passed; both downloaded artifact hashes match the tested candidate.
A fresh hash-pinned installation from the public index, synthetic
Tuya audit, conversion and re-audit passed. No Alpha 6 file was replaced.

The released Core contains the documented aggregate text and Tuya
output bounds. Studio remains experimental source-checkout tooling;
the four synthetic scenarios were tested with the actual Alpha 7
candidate wheel. This is first-party evidence, not independent review.

Beta remains HOLD under [BETA_READINESS.md](BETA_READINESS.md).
Further engineering should address observed usability and acceptance
issues rather than add new engines or inflate test counts. See the
[independent evaluation guide](REVIEW_GUIDE.md). Do not infer adoption
from the release.

The immutable release metadata and bundled guides retain some Alpha 6
references from the candidate source. The package itself is Alpha 7.
Use the current [Quickstart](QUICKSTART.md); do not replace release bytes
or move the tag to correct documentation.
