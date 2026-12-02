"""Run the fixed loopback pilot and emit only bounded outcome identifiers."""
import json
import sys
import unittest

from test_network_chaos import NetworkChaosTests

CASES = (
    ("latency", "test_latency_and_recovery"),
    ("read-timeout", "test_read_timeout_and_recovery"),
    ("disconnect", "test_disconnect_and_recovery"),
)
EXIT = {"pass": 0, "fail": 1, "error": 2}


def observe(test_class=NetworkChaosTests, catalog=CASES, scenario="network-chaos"):
    cases = []
    for identity, method in catalog:
        result = unittest.TestResult()
        test_class(method).run(result)
        if result.testsRun != 1 or result.errors or result.skipped or result.expectedFailures or result.unexpectedSuccesses:
            status = "error"
        elif result.failures:
            status = "fail"
        else:
            status = "pass"
        cases.append({"id": identity, "status": status})
    return {"schema_version": 1, "scenario": scenario,
            "status": max((case["status"] for case in cases), key=EXIT.__getitem__),
            "cases": cases}


def main():
    report = observe()
    print(json.dumps(report, sort_keys=True))
    return EXIT[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
