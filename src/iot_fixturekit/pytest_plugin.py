"""Optional pytest fixture, using the same audit as the command line."""
import pytest

from .audit import audit_file
from .cli import read_json
from .policy import compile_policy


def check_fixture(path, *, profile="generic", policy_path=None):
    """Assert a candidate has no known findings; never report matched values."""
    try:
        policy = read_json(policy_path) if policy_path is not None else None
        if policy_path is not None:
            compile_policy(policy)
        findings = audit_file(path, profile, policy=policy)
    except (OSError, ValueError, TypeError, RecursionError):
        pytest.fail("fixture audit: unreadable or invalid input", pytrace=False)
    if findings:
        rules = ", ".join(sorted({finding.rule for finding in findings}))
        pytest.fail(f"fixture audit findings: {rules}", pytrace=False)


@pytest.fixture
def iot_fixture_check():
    """Return the callable check_fixture(path, profile=..., policy_path=...)."""
    return check_fixture
