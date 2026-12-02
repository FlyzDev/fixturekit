# Beta acceptance worklist — current status and checkpoint 150 baseline

## Current decision — checkpoint 365

**HOLD beta. Published Alpha 10 is available; historical Alpha 8 and 9 evidence remains revision-specific.**

| Gate | Current status |
| --- | --- |
| Published Core | Alpha 10 public bytes and clean installation verified (46972948295); 213 source tests, 21 installed tests, 10 hook cases, five platform jobs; full hook advisory coverage 2/2 |
| Climate Pillow | Historical blocker remediated; official HA harness, Pillow 13.0.0 |
| Supported Studio matrix | Alpha 9: 96/96 checks; 13/13 collection files downloaded and reverified, run 46932673019 at 9c24474; audited tool bootstrap; repeated 96/96, 13/13 files, ten unchanged reports and three successful job summaries in 46934932079 |
| Default Linux/macOS locked extended | Alpha 9: 94/94 extended and 24/24 separate Climate checks; 22/22 collection files reverified, run 46932673122 at 9c24474; six HA inventories, 686 package entries, zero known findings |
| Candidate build evidence | Four run bundles, 44 input and 16 output digest checks passed; unsigned observations |
| Public pages | Alpha 9 mixed starter, checksum, landing page and llms.txt downloaded and byte-verified (46933102070); fresh public installation and positive/negative audit passed; historical Alpha 8 demos preserved |
| Portable offline Studio | P1 public ZIP and SHA-256 byte-verified, 30 members; clean Python 3.9.6 without third-party packages, complete offline workflow and Chrome 320/1280px passed; hosted viewer 46935640597 and Pages 46935639877 accepted |
| Single-file offline Studio | P1 ZipApp public byte verification 4/4, clean Python 3.9.6 with no third-party distributions, 12/12 materialized demo files exact; Pages 46936095589 accepted; viewer 46936225603 all three platforms passed |
| Desktop Studio P2 | Public executable archive and checksum byte-verified; clean Python 3.9.6 CLI; actual Windows Python 3.12.10/Tk 8.6 and macOS Tk widget smoke passed; independent GUI review open |
| Native Windows Studio prototype | Local unsigned x64 console and GUI one-file EXEs built and tested (workspace and actual Tk widgets, PE GUI subsystem and version metadata verified); seven packaging wheel hashes verified; seven packaging wheels advisory scan zero known findings; new Python 3.14.10/OpenSSL 3.5.9 build and frozen probes passed; 18-file pinned draft notice bundle embedded and byte-verified; 18/18 native binaries unchanged, PE mitigation flags and asInvoker verified, Defender custom scan completed without matching new detections; 22-member deterministic local review ZIP verified and tamper rejected; clean host, native advisory, redistribution review and signing pending; not publicly distributed |
| Shared response replay | Two first-party consumer migrations and digest guards accepted; public Alpha 9 portable starter verified (46933794958), 4/4 standalone tests |
| Independent workflow and security review | OPEN; issues #1 and #2 updated to Alpha 9, current public starter and exact review revision; both pinned and still zero comments at checkpoint 342; targeted one-test maintainer pilot added; three first-party evaluations and 29 comparative cases passed; Tuya contributor workflow prioritized; separate Tuya contributor helper enforces four upstream mask requirements, five tests and pinned loader passed; public portable Tuya starter 4/4 files byte-verified, fresh public Alpha 9 setup and 5/5 tests passed; three-platform hosted run 46945051851 passed 3/3; first-party 30-pair machine timing comparison completed; focused voluntary maintainer trial and dedicated Tuya guide live-verified; aggregate repository traffic baseline recorded locally, no attribution or adoption established; existing upstream checks must remain, no independent adoption; CP339–340 synthetic issue-inspired ENUM case retained, manual extraction byte-identical, actual diagnostics required upstream, no contribution |
| Windows HA | Consumer direct pins supported; native Climate and candidate builds unsupported |
| TP-Link real integration research | Scoped switch lifecycle and seven-observation trace passed Linux/macOS (46902518783); pre-release HA only; CP311 stable 2026.12.0 and matching official harness now published, separate A9 hash candidate resolved; CP312 local macOS stable lifecycle passed 1/1, 132/132 inventory audit zero known findings, seven-observation trace byte-identical to pre-release; CP313 explicit stable runner/preparation/verification mode and schema 3 manifest added, separate manual hosted workflow; CP314 stable hosted run 46953164577 passed 2/2; 18/18 evidence files reverified, Linux 129/macOS 132 packages zero known findings, seven-observation traces byte-identical |
| Existing report-contract consumer | CP343–345: first-party Alpha 5 to Alpha 9 development-only hash-lock migration; 2/2 unchanged fixture tests, 9/9 full local suite, hosted CI success at dependency-only commit; no live deployment or independent adoption |
| Published switch consumer | Five source CI jobs and three exact published-wheel rehearsals passed (46903141907, 46903656086); portable export hosted acceptance passed (46904156841); public ZIP deployment verified; downloaded example 9/9 |
| Repository security controls | CP325–328: Secret Scanning, Push Protection, Dependabot Alerts and private reporting enabled and API-verified; no open alerts returned, CP329 SBOM aggregate exact PyPI version visibility 223/223 across 14 lock files; scan completion, per-manifest and native coverage unverified; automatic security updates disabled, hash locks maintained manually; CP330–331 active main history ruleset 28600558 blocks deletion and non-fast-forward updates; default Actions read-only, automatic PR approval disabled; CP332 version tags protected against deletion/update (28600832); CP333 future immutable releases enabled, historical assets remain mutable |
| Audit tooling | Alpha 9 ordinary lock audit 8/8, 106 package entries independently rechecked (46932673106); uv/pip-audit transitive hash lock; hosted dependency matrix 8/8, TP-Link 2/2 and HA probe 2/2; standalone Climate audit-tool migration passed; subsequent Climate startup fix accepted in run 46907195679 (12/12) |
| Cross-host Core reproduction | Alpha 9 Linux/macOS exact wheel and canonical source archive (46934096962); Windows builds pass validation but content and bytes differ; diagnosed generated metadata, archive creator and permission differences (46934170354); exact Windows reproduction remains open; CP303 digest-pinned comparison verified both wheel RECORD tables, 13 unchanged wheel members and 113 unchanged source files, reviewed generated CRLF and permissions differences; CP304 four retained artifact pairs converge under one Mac host, wheel exact published hash and canonical source exact; CP305 Windows 10 x64 Python 3.12.10/zlib 1.3.1 independently executed the same fixed-input experiment, all four pairs match Mac output hashes; CP306 Linux ARM64 Python 3.11.15/zlib 1.3.2 fixed-input execution passed all four pairs and eight direct file comparisons; CP307 fresh exact-source canonical build passed locally on Mac; separate read-only three-platform rehearsal 46949770167 passed 3/3; six normalized artifacts downloaded and byte-verified; raw Windows mismatch retained, canonical path accepted for A9 only |
| Release verification tooling | Separate build/test locks; hosted release-check 46910336130 passed, including real nested hook contracts and inventory audit; four inventories (78 package entries, zero known findings), evidence retained |
| Remaining engineering limitations | Native toolchain portability and host Python/OS/TLS trust remain open; initial audit pip hash verified before execution; corrected direct-target installer accepted across all eight hosted audit jobs (46926408358) and local Windows 3.12; corrected release-check 46926541184 and published rehearsal 46926543267 accepted; nested hook backend restricted to a verified local wheel (hosted 46925597304 passed); exact embedded pip seed verification and version pin accepted (46925747737); installed pip payload comparison accepted (46925902571); read-only publication rehearsal (46909703960) and installed nested hook audit (46910336130) accepted; stable/full integration acceptance and real assistive-technology review (CP309 browser AX/keyboard checks on public landing and Tuya guide passed; actual screen reader user review open; CP310 remote desktop traversal inconclusive, interactive review protocol documented) |

See [current product status](PROJECT_STATUS.md) for the priority order and feature-freeze decision.

The previous baseline and checkpoint entries below are historical,
not competing current release decisions. Do not reopen the historical
Pillow gate absent new evidence. No independent feedback is inferred.
Prioritize demonstrated consumer workflow gaps or actual independent
review findings. The real TP-Link switch research feasibility has been
established with synthetic inputs; the pilot remains separate from the
accepted Studio catalog. The shared runner is accepted for the tested pre-release revision.
The scoped stable 2026.12.0 switch research is accepted at CP314;
full integration and Studio catalog promotion remain separate decisions. Do not repeat already accepted research merely to generate
more checkpoints. No beta publication or scope waiver.


Historical assessment baseline: cb1dca914071d0ee1ef03c7b744edaf963b417b3.
At that assessment the published Core was 0.1.0a7 (tag commit
c919b8e5651d73d7b2082d1f3d451b63cbe31b92). The 50 commits since
the tag did not modify src/ or tests/. Studio remains source-checkout
experimental tooling. This worklist prioritizes, but does not waive,
the roadmap's release criteria.

## Confirmed first-party baseline

- Released wheel, clean synthetic onboarding, installed hook and Core
  tests: prior first-party pass; Core source/test tree unchanged.
- Studio: 118 local regressions, 47-check extended catalog previously
  passed, offline collection verification and responsive/keyboard/print
  checks. No independent or physical-device acceptance claimed.
- Four ordinary wheel-only locks, eight hosted audit jobs, optional
  Linux/macOS HA candidate builds, pinned Go proxy and 14 workflow
  policies. Climate and default HA resolution are not fully locked.
- All eight workflows at 07f0f56 and all nine automatically triggered
  workflows at cb1dca9 passed.
- Current supported unified matrix at cb1dca9 passed all three jobs:
  https://github.com/FlyzDev/fixturekit/actions/runs/46877983597 .
  Downloaded artifacts independently reverified locally: Linux 36/36,
  macOS 36/36, Windows consumers 24/24, all 13 collection files verified.
  Native Windows climate remains unsupported. This is first-party
  acceptance of that revision, not a perpetual guarantee.

## Ordered work and closure evidence

| Priority | Item | Closure evidence |
| --- | --- | --- |
| P0 | Independent workflow and security evaluation | Actual external reviewer feedback on issues #1/#2 or private security channel; disposition of findings; no self-review presented as independent |
| P0 | Climate Pillow advisory gate | Compatible supported upstream dependency set, complete fresh advisory scan and passing climate/lab tests; alternatively an explicitly approved scoped release decision with documented residual risk |
| Closed at cb1dca9 | Current supported platform matrix | 3/3 jobs, 96/96 recorded checks, 13/13 collected files verified; rerun after relevant changes |
| P1 | Consumer usefulness | Real integration test improvements in existing Cosa/Tapo or another justified workflow; document avoided manual work and limitations, not popularity metrics |
| P1 | Core resource/failure review | Targeted malformed/oversized/nested and error-path review across supported public entry points; evidence of remaining limitations |
| P1 | Accessibility | Real assistive-technology and independent usability review; first-party Chrome and PDF inspection already done |
| P2 | Build provenance and optional lock coverage | Tooling transitive locks, compiler/OS and cross-host native reproducibility; HA candidate promotion only with justified acceptance |

Open issues #1 and #2 had zero comments at inspection. Do not infer
adoption or invent feedback. Full native Windows HA/climate portability,
real bundled integration lifecycle acceptance, HAR/Collect/Registry
experiments and other roadmap proposals remain explicitly open.
No scope reduction is approved by this assessment.

## Decision

HOLD beta. Do not publish a beta, move an existing release tag,
or add unrelated engines just to accumulate tests. Next actionable
engineering step: review the remaining Climate upstream compatibility
gate and targeted public entry-point failure behavior. The published
pytest-homeassistant-custom-component 0.13.375 still requires HA
2026.10.4; HA 2026.11.3 requires Pillow 13.0.0. No compatible newer
released test harness was found. Do not force incompatible pins.
If no actionable failure or compatible upstream change exists, the
independent review requirement is a real blocker, not a reason to
generate more checkpoints. Keep the published alpha available.

Checkpoint 152 follow-up: targeted Core resource review found and
fixed blocking special-file input paths in unreleased source.
182 Core and 19 installed-wheel integration tests passed locally.
Current supported matrix evidence applies to its earlier revision;
new Core CI is required. Continue with targeted parser/failure
boundaries only when a concrete gap is identified.


## Current Alpha 8 follow-up — checkpoint 162

Published Core 0.1.0a8 is verified on GitHub and PyPI; release tag
a631a6d9f47b27a8def1c6e4beca60a83cc57a8f. The targeted Core resource
review delivered file and JSON limits and lower audit resource use.
Local acceptance was 197 Core tests, 19 installed integration tests,
and 47/47 extended Studio checks with migrated Alpha 8 pins.
The earlier Alpha 7 platform evidence is historical. The new Alpha 8
platform and optional HA candidate acceptance remain in progress.
First attempts of consumer smoke, shared climate and locked dependency
audit failed to resolve Alpha 8 on some hosted runners, although other
runners resolved it. Logs show version-not-found errors, not test or
hash failures. Failed jobs were rerun unchanged; consumer smoke passed
on attempt 2. No pins or protections were relaxed.

P0 remains independent review and the Climate Pillow advisory.
Current platform acceptance needs completion at e356ce2.

## Hosted Alpha 8 acceptance — checkpoint 163

All 12 migration workflows at e356ce2 completed successfully, including
the three package-index propagation retries. The new supported platform
matrix 46883237524 passed Linux/macOS all and Windows consumers:
96/96 checks, 13/13 collection files independently reverified locally.
Network workflow 46883231028 passed; its four downloaded collections
were reverified (extended 47/47, HTTP 3/3, Kasa 5/5, HA 3/3).
The experimental HA candidate run 46883230904 passed both OS jobs;
all four installed inventories contain Alpha 8 and have complete
advisory coverage with zero known findings. Toolchain input digests
match the exact migration revision, and retained wheel-manifest
digests and opt-in Studio execution were verified. This is observed
build evidence, not independent attestation.

The current supported platform gate is closed at e356ce2; native
Windows Climate remains unsupported. Review issues #1 and #2 were
updated in place for Alpha 8, preserving their independent-feedback
purpose. Both remain open with no comments. Historical public demos
are not relabeled. Beta remains HOLD: independent review and the
Climate Pillow advisory are still open. No release gate waived.

## Climate remediation candidate — checkpoint 164

The old test harness compatibility dead end has a supported migration
path: official pytest-homeassistant 2026.11.3 with HA 2026.11.3 and
Pillow 13.0.0. Complete local audit of 129 distributions found no
known advisories; 50 selected tests and 12 structured checks passed.
The fixed helper adapts three verified import statements in the
disposable pinned upstream tests. No forced dependency override.
Await fresh hosted Climate audit, standalone lab and platform
acceptance before closing the Pillow gate. Independent review
remains a real blocker.

## Climate hosted acceptance — checkpoint 165

Historical Climate Pillow gate closed for the tested official
HA 2026.11.3 harness: local 129-package and hosted Linux
127-package inventories had zero known findings, Pillow 13.0.0
confirmed. Shared scenario and standalone lab passed, as did all
eight workflows at d3ea1f8. Supported unified matrix 46884849584:
96/96 checks and 13/13 files reverified. New metadata-based audit
inventory replaces pip freeze to include bootstrap pip in future
hosted coverage; validation pending. Full native Windows Climate,
transitive locking and independent review remain open. Beta HOLD.

## Current checkpoint 173: locked execution and remaining priorities

The historical Climate Pillow gate is closed for the tested
official harness. Full locked extended acceptance passed on Linux
and macOS (46888630639), 94/94 checks and 16/16 files; six
candidate inventories clean. CLI default switches to hash-checked
HA candidates on Linux/macOS; Windows consumers retain direct
pins, and native Windows Climate is unsupported. Explicit
--ha-direct remains a compatibility choice, never a fallback.
New default-routing CI is required. Independent reviews remain
P0; avoid adding unrelated features or inflating test counts.
