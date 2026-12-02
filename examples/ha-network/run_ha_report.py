"""Emit fixed Home Assistant network outcomes without private diagnostics."""
import json
import sys

from test_coordinator_network import CoordinatorNetworkTests
from run_report import observe, EXIT

CASES = (
    ("timeout-availability", "test_timeout_availability_recovery"),
    ("disconnect-availability", "test_disconnect_availability_recovery"),
    ("scheduled-state-unload", "test_scheduled_state_publication_and_unload"),
)


def main():
    report = observe(CoordinatorNetworkTests, CASES, "ha-network")
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
