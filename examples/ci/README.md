# Add FixtureKit to an existing GitHub Actions project

Copy fixture-audit.yml into your own repository's .github/workflows directory
and audit_tree.py into scripts/audit_tree.py.
It uses a hosted Ubuntu runner, read-only permissions, and the published PyPI Alpha 10
wheel pinned by SHA256. No secrets or device access are needed. Adjust the
directory to a small, reviewed fixture tree and update the path filter.
The helper audits JSON files in one deterministic, relative-path-sorted
invocation, preserving the installed audit's 0/1/2 exit status and global
file ordinals. The normal audit never uploads fixture contents or prints file paths.
It rejects empty selections, matching special files and file symlinks,
and skips directory symlinks and supported junctions. It accepts at most
4,096 matching files and 20,000 enumerated entries. These are selection
limits, not an OS sandbox; use a trusted, reviewed tree without concurrent
modifications. The helper works with Python 3.12 on the supported platforms.

For a repository with separate profile directories, run the following in
separate CI steps or jobs so an earlier failure does not hide another group:

    python scripts/audit_tree.py tests/fixtures/general --profile generic
    python scripts/audit_tree.py tests/fixtures/tuya --profile tuya
    python scripts/audit_tree.py tests/fixtures/plugwise --profile plugwise

Each group starts its own file ordinals at 1. The helper selects JSON
(or XML for Plugwise), case-insensitively, and does not cover unlisted formats.

To resolve a finding's file_index, reproduce the selection locally with
the same root, profile and unchanged tree:

    python scripts/audit_tree.py tests/fixtures/tuya --profile tuya --list-only

This prints relative paths and ordinals, does not audit file contents,
and returns 0 for a nonempty valid selection. Do not use it in shared
CI logs or upload its output: filenames may themselves be sensitive.
Changing the tree or profile can change the ordinals.

For machine-readable aggregate reporting instead of per-file rows:

    python scripts/audit_tree.py tests/fixtures/tuya --profile tuya --summary

The single JSON object has schema_version 1, profile, status, files,
clean, with_findings, invalid and files_by_rule. Rule counts represent
the number of files with each rule, not the number of occurrences.
A file can contribute to multiple rule counts. A selection error returns
status error with a fixed error identifier instead of file totals.
Exit codes remain 0 (pass), 1 (findings), 2 (invalid/error).
Summary mode is mutually exclusive with --list-only. The default
per-file audit and its existing output are unchanged. The summary
does not include paths or matched values, but still requires normal
review before sharing; counts do not certify privacy.

The CI starter uses aggregate mode with --github-summary to append
a Markdown count table to the runner-provided GITHUB_STEP_SUMMARY.
It does not require any additional GitHub permissions. JSON still
appears on stdout; the optional Markdown contains fixed labels and
counts only. If writing the step summary fails, the command returns
2 and emits a fixed stderr error, even if the JSON audit status is pass.
For per-file diagnostics, repeat the audit locally without --summary.
The --github-summary option requires --summary and an existing
runner-provided output path; it is not needed for local use.

To export a JUnit-style XML report for CI test-report tools:

    python scripts/audit_tree.py tests/fixtures --summary --junit report.xml

Each selected file is represented by a numbered test case, with
findings as failures and invalid inputs as errors. Selection failure
creates one synthetic error case, not a successful empty test suite.
Only fixed rule IDs and ordinals are included; no fixture names or
matched values. The output must be a new file. Write failures return
2; do not treat a partially written report as valid. JSON stdout and
audit status are unchanged. Use a separate output directory outside
the audited tree, and review reports before sharing. The option can
be combined with --github-summary. The published smoke workflow
retains its synthetic JUnit report for seven days.





Generic mode is the default. For Tuya, Overkiz, Kasa/Tapo or PyISYox JSON, choose the corresponding
profile. For Plugwise XML, use a separate job with --profile plugwise. Do not apply the same profile indiscriminately to mixed formats. The audit cannot
replace existing redaction or human review. Run it locally before committing
any fixture: CI is too late to prevent sensitive data entering Git history.

The template is optional; pre-commit and pytest remain supported.
See the project pilot issue for feedback on false positives and setup time.


For reviewed synthetic placeholders shared across JSON fixtures, the
helper also accepts --policy /path/to/reviewed-policy.json in default
and summary audit modes. Keep the policy outside the selected fixture
tree. The installed Alpha 10 exact-path MAC placeholder policy applies
to every selected file; no wildcard, credential or global exemptions
are added. Invalid policies stop the scan with exit 2. Listing and
Plugwise XML modes do not accept policies. Use a separate tree and
policy for each reviewed fixture convention.


## Multiple reviewed fixture groups

Copy audit_groups.py beside audit_tree.py into scripts/. Create a
reviewed fixturekit.json configuration at the repository root:

```json
{
  "schema_version": 1,
  "groups": [
    {"id": "general", "root": "fixtures/general", "profile": "generic"},
    {"id": "tuya", "root": "fixtures/tuya", "profile": "tuya"},
    {"id": "shelly", "root": "fixtures/shelly", "profile": "generic",
     "policy": "policies/shelly.json"}
  ]
}
```

    python scripts/audit_groups.py fixturekit.json

Paths are relative to the configuration directory, not the working
directory. Adapt them to existing reviewed fixtures. Only forward-slash
relative paths are accepted; parent traversal, linked path components,
overlapping roots and duplicate group identities are rejected. The
configuration and referenced policies must not be selected fixtures.
The helper accepts at most 16 groups and 4096 selected files overall.
All groups are preflighted before auditing. An invalid configuration,
policy or selection aborts with a fixed error; otherwise every group
runs even if an earlier file has findings or is invalid.

The versioned JSON report contains aggregate totals and ordered group
summaries. Exit codes retain 0/1/2 precedence. Group IDs appear in
reports, so use public, non-sensitive labels. This helper does not
emit fixture paths or values. For JUnit, Actions Markdown or local
file-index mapping, use audit_tree.py on individual groups.
This is an optional source-checkout helper, not an installed command
or a filesystem sandbox. Use a trusted configuration and tree.


A ready-to-run synthetic repository layout is provided in mixed-fixtures/.
From the FixtureKit checkout, with the released package installed:

    python examples/ci/audit_groups.py examples/ci/mixed-fixtures/fixturekit.json

The four groups cover generic JSON, Tuya JSON, Plugwise XML and
Shelly-style JSON with an explicit reviewed placeholder policy. All
four are expected to pass. Removing only the Shelly policy from a
disposable copy produces a MAC finding and exit 1.

For CI, use fixture-audit-groups.yml instead of fixture-audit.yml
as .github/workflows/fixture-audit.yml. Copy both helper scripts
into scripts/ and adapt the configuration and path filters together.
The sample workflow watches fixtures/, policies/, configuration and
both scripts, uses read-only permissions, pinned action revisions and
the exact published Alpha 10 wheel hash. It emits the group JSON report
and fails the job on nonzero exit. Review the configuration before
using it; this example is not a claim of external integration adoption.


## Portable mixed-profile starter

    python scripts/export_group_consumer.py mixed-starter.zip --version a9

The exporter creates a new deterministic ZIP with a fixed twelve-file
inventory, including the synthetic groups, both helpers, installation
instructions, license, hash-pinned requirements and CI template.
Extract it outside the source checkout and follow its README.
The published consumer smoke rehearses the ZIP in a fresh environment
and retains the ZIP as a seven-day artifact. Only the initial package
installation needs network access. The archive is not a new PyPI
release and does not include real device data.

Alpha 9 starter download: [ZIP](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip) and [SHA-256](https://flyzdev.github.io/fixturekit/downloads/fixturekit-mixed-starter-a9.zip.sha256). CI compares the checked-in archive bytes with a fresh export.

The historical Alpha 8 ZIP and checksum remain unchanged. The exporter defaults to Alpha 8 for the historical CI rehearsal; select --version a9 to reproduce the published Alpha 9 bundle. The copyable current-source templates use Alpha 10; the historical portable ZIPs retain their own pins.

## Separate HAR-only audit (Alpha 10)

This optional source-checkout example was added after the immutable
Alpha 10 release. Obtain all three helper/workflow files from the same
trusted repository revision; they are not installed Core commands.

For reviewed HTTP archive fixtures, copy `fixture-audit-har.yml` into
`.github/workflows/`, and copy `audit_har_tree.py` and `audit_tree.py`
into `scripts/`. Keep the original JSON/XML jobs unchanged. The new job
uses an exact hash-pinned Alpha 10 wheel and a dedicated reviewed
`tests/fixtures/har` tree. Locally, using the same installed version:

    python scripts/audit_har_tree.py tests/fixtures/har

The helper selects only .har files, case-insensitively. It uses the
existing bounded selection and aggregate reporting, fails on empty
selection or a version mismatch, and preserves exits 0/1/2. Optional
`--github-summary` and `--junit report.xml` use the existing path-free
reporting. A version mismatch returns a fixed JSON error without a
GitHub Markdown summary. Review results locally before sharing.
This is not a capture or sanitizer; keep existing redaction and manual
review. See the [synthetic HAR trial](../../QUICKSTART.md#check-an-http-archive-without-a-live-device).
The version-pinned Alpha 8/9 portable ZIPs are unchanged.

### One-file HAR CI setup (networked runner)

Alternatively copy [fixture-audit-har-single.yml](fixture-audit-har-single.yml)
as `.github/workflows/fixture-audit-har.yml` in the consumer repository.
No helper scripts need to be copied. The job checks out the consumer and
public FixtureKit source into separate directories, verifies the full
helper commit SHA, and installs the same hash-pinned Alpha 10 wheel.
It refuses symlinked fixture root ancestors and uses the same aggregate
report and exit codes as the copyable helper. Use a GitHub-hosted runner
with access to GitHub and PyPI. Review the pinned source before use;
updating the helper revision is an explicit maintenance step. Keep the
three-file version if you prefer vendored helper code or local execution.
Do not add both workflow variants to the same project.
