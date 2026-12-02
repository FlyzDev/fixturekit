# Distribution and hook review

First-party candidate rehearsal, 2026-12-02. No publication or version change.

From a clean checkout of e486eef, uv built a source archive and a wheel
in a disposable directory. Twine 7.0.0 strict checks passed for both.
The archive member checker passed; the new security, compatibility,
beta and resource documents and regression tests were present.
The wheel includes the core Python package, not Studio. Studio is
a source-checkout experiment; the source archive is not a complete
Studio checkout either. These candidate files still use alpha 0.1.0a6
metadata and must not replace or be published as the existing release.

A separate synthetic Git consumer repository used pre-commit 4.7.0
and the actual manifest at the fixed local checkout revision. Results:

| Input | Expected and observed hook behavior |
| --- | --- |
| Clean JSON under fixtures | Pass |
| Synthetic sensitive-field finding | Fail, underlying CLI exit 1 |
| Duplicate JSON key | Fail, underlying CLI exit 2 |
| File outside fixture/golden scope | Skip |

No matched synthetic marker appeared in the hook logs. The pre-commit
wrapper returns 1 for either kind of hook failure, so downstream users
should not expect the wrapper to preserve the underlying exit code.
The hook only checks files selected by its manifest.

## Reproduce on a trusted Git checkout

Install pre-commit in a disposable Python environment, then run:

    python scripts/check_precommit.py

The check installs the actual hook from the current committed HEAD in
a disposable repository and cache. Dependency installation may need
network access. It does not alter your existing repository's hook
configuration. Run the release candidate workflow for combined archive,
installed-package and hook checks. The workflow has read-only repository
permissions and does not publish.

Member checks and successful installation do not establish byte-for-byte
build reproducibility or complete supply-chain safety. Independent
review, reproducibility assessment and remaining beta gates stay open.

## Controlled build repeatability

Two independent clean local checkouts of a89a591 were built on macOS arm64
with CPython 3.12.14, build 1.6.1, setuptools 84.2.1, wheel 0.48.0,
packaging 26.4 and pyproject-hooks 1.3.3. Both builds used no build
isolation in a disposable environment, SOURCE_DATE_EPOCH=1796199766
(the commit timestamp), PYTHONHASHSEED=0 and TZ=UTC.

The wheel files were byte-identical, SHA-256:
`5974a54f3734558f87c415ccf0a86888e2a86926e87febe81b802bb37e7e74f8`.
The source archives had identical member names, file contents and
non-time member metadata, but differed in 97 member modification
timestamps and the gzip header timestamp. Source archives were not
byte-identical. This is local same-environment repeatability evidence,
not independent or cross-platform reproducibility. Do not publish
these rehearsal artifacts under the existing alpha version.

The hosted release-check workflow previously failed to parse a quoted
run scalar followed by unquoted arguments. It now uses a YAML block
scalar, and ordinary CI checks workflow YAML syntax using PyYAML
already installed through pre-commit. This is syntax validation, not
full GitHub Actions semantic validation. The release-check build now
uses the observed build tool versions and commit-derived epoch; source
archive timestamp normalization remains an open task.

## Source archive timestamp normalization

The read-only hosted release check at 1a6690e
([run 46841143725](https://github.com/FlyzDev/fixturekit/actions/runs/46841143725))
passed build, archive validation, source tests, installed-wheel tests
and the actual pre-commit hook.

A subsequent candidate-only normalizer rewrites gzip and tar member
timestamps to the commit-derived epoch, removes timestamp PAX overrides,
and preserves member content, order and non-time metadata. It takes
trusted local build output only, rejects unsupported archive members
and existing destinations, and never extracts files to disk. The
16 MiB compressed-file and member-payload limits and 2,048 member limit
are sanity checks, not a general untrusted-archive security sandbox.

Reprocessing the two earlier archives at the same epoch produced
identical normalized source archives, SHA-256:
`675d8ef7ffa1cd057d4cfe0fd88a8a7aff25a6c2e88084f518fd397179babf41`.
The existing wheels remain unchanged. Tests cover preserved bytes and
metadata, idempotence, no overwrite and unsupported members.
The read-only candidate workflow now normalizes its own generated
archive before checking and testing it. The published alpha workflow
and previously published artifacts are untouched. This procedure does
not establish independently reproducible or cross-platform builds.

## Candidate inventory and internal consistency

The normalized candidate release check at d2ee9f5
([run 46841534978](https://github.com/FlyzDev/fixturekit/actions/runs/46841534978))
passed. The candidate checker now verifies the fixed core wheel inventory,
consistent distribution names, unique archive members, ordinary file
types, source root and parent directories, and file/member size limits.
It validates every wheel RECORD SHA-256 and length against the actual
member bytes and compares all packaged core modules and the license
byte-for-byte with the source archive. This is an internal consistency
check for trusted locally generated candidates, not authenticity or
provenance verification, a complete source allowlist, or a safe parser
for untrusted archives. A malicious party could modify both archives.
The fixed wheel inventory may need an explicit update when packaging
tools or the package layout change. Published alpha files are unchanged.

## Alpha 9 cross-host reproduction (checkpoint 257)

Rebuilt the exact published revision 33f04e6a0abf74160ca6be573ce46a3d6f4d7ea9
in a clean detached macOS ARM64 checkout using CPython 3.12.14 and
the revision's hash-locked release-build environment (26 installed
packages). Epoch 1796231149, PYTHONHASHSEED=0, TZ=UTC, no build isolation.
Compared with the exact accepted Linux CI artifacts (46931422432).
The wheel matched byte-for-byte, SHA256
f07ea7f6a5cf6985ecb8216639d7ede2c4ba840f50bb7f464ac13e8afc642288.
All 15 wheel and 116 source file contents matched. The normalized
sdist differed: 176338 bytes on macOS vs 176337 on Linux. Tar member
order, modes, timestamps, types and sizes matched; all 137 members
differed in uid/gid/uname/gname. Gzip headers matched.

Added opt-in --canonical-owner to the trusted-output normalizer.
It sets uid/gid to zero and owner/group names to empty strings, leaving
the original timestamp-only behavior as default. Applying it to both
already-built archives on the same macOS host produced identical
bytes (SHA256 928c590740cce655f22428154666e120bebe9f48b024a24cbee2dc3bae6e02ca).
Five normalizer regressions passed, including ownership and idempotence.
This isolates a specific cross-host metadata difference but does not
prove independent cross-host canonical compression reproducibility.
The published Alpha 9 archives, hashes, release tag and publication
workflow remain unchanged. The canonical copies are local experiments,
not release candidates or replacement artifacts.
