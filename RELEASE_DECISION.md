# Release decision — 2026-12-02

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
