# Release decision — 2026-12-02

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
