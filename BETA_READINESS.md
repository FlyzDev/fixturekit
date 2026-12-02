# Beta readiness — current alpha baseline

This is a release gate, not a beta release announcement. FixtureKit remains
at published alpha 0.1.0a6. Evidence recorded on 2026-12-02 is from
first-party testing, not independent certification.

## Candidate scope

- **Core:** dependency-free Python 3.9+ projection, audit and Tuya conversion;
  optional pytest integration and pre-commit hooks. Published wheel and
  source distribution are available at the alpha tag.
- **Studio:** experimental source-checkout workflow for the four fixed
  synthetic climate/Cosa/Kasa reports, their validation, collection and
  offline HTML display. Studio is not installed by the alpha wheel.
  Execution needs Git, uv, Python 3.13/3.14 environments and public
  dependency/source downloads. Rendering completed reports is offline.
- **Excluded:** live device access, arbitrary scripts/captures, universal
  firmware compatibility, GUI control service, passive capture, and the
  unfinished Studio Network Chaos integration. The separate loopback
  pilot is not part of the unified runner.

The proposed scope does not change the existing roadmap exit criteria.
Do not label this baseline beta or stable until those gates are met.

## Evidence and remaining gates

| Gate | State | Evidence or next action |
| --- | --- | --- |
| Released alpha install and documented synthetic quickstart | First-party pass | Clean Python 3.12 environment, verified published wheel, release tag, audit and conversion commands |
| Published pytest integration | First-party pass | Installed-wheel integration tests in disposable environment |
| Unified Studio execution | First-party pass | Mac mini full run and hosted [run 46837959855](https://github.com/FlyzDev/fixturekit/actions/runs/46837959855), 36/36 expected checks, manifest hashes verified |
| Dashboard schema and structural tests | First-party pass | 63 Studio tests at c188fba; real hosted reports re-rendered |
| Supported core platform matrix | Recheck candidate revision | Existing Linux, macOS, Windows CI; not equivalent to full Studio portability |
| Fresh Studio setup on other platforms | Open | Verify newcomer experience and supported interpreter/dependency versions |
| Dashboard visual/accessibility review | Open | Actual browser desktop/mobile and print review of current design |
| Threat model and resource bounds | Partial | [First-party threat model](THREAT_MODEL.md) documented; [representative resource measurements](RESOURCE_MEASUREMENTS.md) and cross-entry-point rejection checks completed; aggregate JSON text budget, bounded Tuya candidate output and bounded runner stdout added in source; broader mitigation review and independent assessment remain open |
| Distribution and pre-commit | First-party pass | [Local candidate archive and hook review](DISTRIBUTION_REVIEW.md); same-environment wheel and normalized source archive repeatability passed; hosted normalized candidate passed; internal wheel/source integrity checks strengthened; independent/cross-platform reproducibility pending |
| Schema and migration contract | First-party documented | [Compatibility and migration contract](COMPATIBILITY.md); alpha behavior remains experimental, stable compatibility guarantees pending |
| Independent security and consumer review | Open | Use review issue and private security reporting; no real diagnostics |
| Remaining roadmap criteria | Open | Reconcile scope with stages 1–4, including separate network acceptance |

## Release decision

**HOLD beta.** Current first-party test evidence is promising, but no
independent review or full candidate assessment has established that all
security, usability and roadmap gates are satisfied. Do not change version,
publish a new distribution or claim support for unverified workflows on
the strength of this document.

## First-time reviewer path

1. Follow the released-package [Quickstart](QUICKSTART.md) on synthetic
   data. Report setup friction and whether the expected output is useful.
2. For Studio, use the source-checkout instructions in
   [Studio](examples/studio/README.md). Run the local prerequisite check,
   select the consumer scope for a smaller trial, then inspect the dashboard.
3. Report expected versus observed behavior, environment versions, setup
   time and any manual steps avoided. Share only reviewed synthetic cases.
   Use [pilot issue #1](https://github.com/FlyzDev/fixturekit/issues/1) for
   workflow feedback and [review issue #2](https://github.com/FlyzDev/fixturekit/issues/2)
   for technical review. Follow [SECURITY.md](SECURITY.md) for vulnerabilities.

Do not infer independent adoption from this first-party evidence.
