# CI operations — checkpoint 301

Sampled the latest 100 GitHub Actions runs at checkpoint 301 (22 distinct
head revisions). This is not a complete history or a billing report.
The always-triggered comparison and replay workflows each appeared 12
times; Core Tests appeared 12 times. Native Windows inventory-only
documentation also triggered the HA provenance, network chaos, shared
climate and Studio viewer workflows.

For a conservative counterfactual, inspected the changed files for each
sampled completed push run. Eight runs would not be needed under the
new exact documentation-only exclusions, assuming the single-commit
file set matches the event's changed-file set:

| Workflow | Observed runs potentially avoided | Sum of elapsed seconds |
| --- | ---: | ---: |
| Optional comparison example | 2 | 352 |
| Offline replay example | 2 | 41 |
| Experimental HA wheel provenance | 1 | 280 |
| Loopback network chaos pilot | 1 | 214 |
| Shared climate scenarios | 1 | 97 |
| Local Studio report viewer | 1 | 34 |
| Total | 8 | 1018 |

Elapsed time is run_started_at to updated_at, summed across workflows;
parallel jobs overlap. This is neither runner minutes nor actual future
savings. The sample contains two Core Tests runs that also appear
unnecessary, but they remain intentionally unchanged.

## Narrow push-only exclusions

Comparison and replay ignore pushes consisting solely of the explicit
status, roadmap, review/pilot and native Windows inventory/prototype
Markdown files listed in their paths-ignore blocks. The other four
workflows retain their existing positive path filters and exclude
only the two exact native Windows documentation paths at the end.
Any other matching path still triggers them. No general Markdown
exclusion, no changes to test jobs, matrix, locks, permissions,
pull-request triggers or manual dispatch. Core Tests still runs its
original matrix, including workflow-policy and archive verification.
Native source/build scripts and artifact changes are not excluded
from the comparison/replay rules. GitHub's changed-file filtering
limits still apply; manual dispatch remains available.

Verified by comparing parsed before/after YAML for all six workflows:
everything except push triggers is equal. All 18 workflow-policy
checks, negative policy tests and publication rehearsal passed locally.
No claim of hosted trigger acceptance until observed on subsequent
pushes. Keep release and dependency audit gates unchanged.

## Checkpoint 302

Main de1ee93 and Pages 46947143131 confirmed. The Actions queue still
contained older revisions; no hosted trigger outcome for de1ee93 was
observed at the time of inspection. Absence of a new run is not proof
of a skip while delivery is delayed. Added a regression in the existing
workflow-policy test suite to guard the exact exclusion lists and
preserve PR/manual triggers. All three policy regression tests, all
18 workflow checks and the publication rehearsal passed locally.
No jobs cancelled or rerun. Actual savings remain unverified.
