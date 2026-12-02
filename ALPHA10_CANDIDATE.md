# Alpha 10 candidate — unreleased

Published Core remains 0.1.0a9. This candidate adds scoped HAR credential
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
