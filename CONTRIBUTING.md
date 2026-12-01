# Contributing

FixtureKit welcomes independently reviewed contributions that address a real
test-fixture workflow. All examples and regression tests must be synthetic
or accompanied by explicit permission and a documented privacy review.

- Start with a small, reproducible problem and explain why existing tooling
  does not already solve it.
- Keep protocol-specific behavior narrowly scoped. Do not weaken default
  audit rules to silence a test.
- Include tests for accepted and rejected inputs, error behavior and
  non-disclosure. Never commit raw device diagnostics, private identifiers
  or credentials.
- Run the standard tests and installed-package integration tests:

      PYTHONPATH=src python -m unittest discover -s tests
      python -m pip install '.[pytest]' pre-commit
      python -m pytest integration_tests -q
      pre-commit validate-manifest .pre-commit-hooks.yaml

- Review AI-assisted changes yourself and be able to explain them. Respect
  upstream projects' contribution and AI policies. Do not submit autonomous
  issues, pull requests or comments to third-party projects.

See SECURITY.md for suspected vulnerabilities. Contributions do not imply
that any fixture is certified safe to share.

See [community conduct](CODE_OF_CONDUCT.md). Independent reviewers are welcome;
review synthetic examples, report specific reproducible findings, and use private
vulnerability reporting for security issues.
