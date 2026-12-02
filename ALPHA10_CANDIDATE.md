# Alpha 10 candidate and GitHub publication

GitHub immutable prerelease v0.1.0a10 was published from exact candidate
382dab331369102a706bba95b1e22ebd278c2427 on 2026-12-02 UTC. Release
check 46972161895 and platform/replay/comparison/Pages CI passed.
All four uploaded assets were downloaded and byte-verified before and
after publication. PyPI publication 46972948295 passed; both public distribution bytes
match, and fresh hash-pinned public index installation passed. Independent review open; beta HOLD.

## Historical candidate scope and acceptance plan

At candidate preparation, published Core was 0.1.0a9. This candidate adds scoped HAR credential
header and cookie auditing, recognized malformed-container rejection and
case-insensitive pre-commit extension selection. No new runtime dependencies,
fixture schema, public API or automatic redaction. Existing ordinary JSON
behavior and output privacy boundaries remain in scope. See COMPATIBILITY.md
and THREAT_MODEL.md for limitations.

PR #4 was merged at 5575aa44a3a7754ef8afcc0341fe4ebd0b19912d. The exact
premerge head 0d223afd559957709007aab3e58e70f76f34f6d0 passed both hosted
five-platform Tests matrices, Replay and Optional Comparison jobs. Local
HAR tests 13/13, installed integrations 21/21 and actual hook 10/10 passed.
The premerge builds used Alpha 9 metadata and must not be published.
New versioned candidate acceptance is required.

Before publication: exact candidate platform matrix, read-only release
check, source and installed wheel tests, actual nested hook inventory and
advisory assessment, archive contents and downloaded artifact hashes.
Require a separate decision for the exact retained bytes and follow the
immutable-release procedure in RELEASE_DECISION.md. Do not alter existing
tags, archives, consumer pins or publication workflow yet. Independent
review remains open; beta HOLD. No publication is authorized here.
