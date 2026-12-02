# Beta acceptance worklist — checkpoint 150

Assessment baseline: cb1dca914071d0ee1ef03c7b744edaf963b417b3.
Published Core remains 0.1.0a7 (tag commit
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
- All eight workflows at 07f0f56 passed. At cb1dca9 the Core, viewer,
  replay, lock audit and Pages workflows passed; comparison, climate,
  network and HA candidate workflows were still running when checked.
- The supported unified matrix was last run at b09e043. A fresh
  read-only manual CI run was dispatched against cb1dca9:
  https://github.com/FlyzDev/fixturekit/actions/runs/46877983597
  (queued at dispatch; Linux/macOS all, Windows consumers; not yet a pass).

## Ordered work and closure evidence

| Priority | Item | Closure evidence |
| --- | --- | --- |
| P0 | Independent workflow and security evaluation | Actual external reviewer feedback on issues #1/#2 or private security channel; disposition of findings; no self-review presented as independent |
| P0 | Climate Pillow advisory gate | Compatible supported upstream dependency set, complete fresh advisory scan and passing climate/lab tests; alternatively an explicitly approved scoped release decision with documented residual risk |
| P0 | Current supported platform matrix | Finished current default unified jobs on Linux/macOS/Windows consumers, verified collected reports; native Windows climate remains unsupported |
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

HOLD beta. Do not publish, change the version, move the release tag,
or add unrelated engines just to accumulate tests. Next actionable
engineering step: inspect the new supported matrix and resolve actual
failures; review the remaining Climate upstream compatibility gate.
If no actionable failure or compatible upstream change exists, the
independent review requirement is a real blocker, not a reason to
generate more checkpoints. Keep the published alpha available.
