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
