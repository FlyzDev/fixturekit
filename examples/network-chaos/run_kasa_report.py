"""Emit fixed Kasa transport outcomes without connection details."""
import json
import sys

from run_report import observe, EXIT
from test_kasa_network import KasaNetworkTests

CASES = (
    ("latency", "test_kasa_latency"),
    ("read-timeout", "test_kasa_timeout"),
    ("disconnect", "test_kasa_disconnect"),
    ("retry-recovery", "test_kasa_retry_recovers"),
    ("retry-exhausted", "test_kasa_retry_exhausted"),
)


def main():
    report = observe(KasaNetworkTests, CASES, "kasa-network")
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
