# Add FixtureKit to an existing GitHub Actions project

Copy fixture-audit.yml into your own repository's .github/workflows directory.
It uses a hosted Ubuntu runner, read-only permissions, and the released alpha
wheel pinned by SHA256. No secrets or device access are needed. Adjust the
directory to a small, reviewed fixture tree and update the path filter.
The example fails if no matching files exist. It audits JSON files only,
without following directory symlinks, and never uploads fixture contents.

Generic mode is the default. For Tuya or Overkiz JSON, choose the appropriate
profile and use separate jobs for different fixture formats. The audit cannot
replace existing redaction or human review. Run it locally before committing
any fixture: CI is too late to prevent sensitive data entering Git history.

The template is optional; pre-commit and pytest remain supported.
See the project pilot issue for feedback on false positives and setup time.
