"""Strict report contract for the optional loopback network pilot."""

IDENTITY = "network-chaos"
TITLE = "Loopback network chaos"
CASES = {
    "latency": "Latency and recovery",
    "read-timeout": "Read timeout and recovery",
    "disconnect": "Disconnect and recovery",
}
EXIT = {"pass": 0, "fail": 1, "error": 2}


def validate(report):
    if type(report) is not dict or set(report) != {"schema_version", "scenario", "status", "cases"}:
        raise ValueError("invalid network report")
    if type(report["schema_version"]) is not int or report["schema_version"] != 1 or report["scenario"] != IDENTITY:
        raise ValueError("invalid network identity or version")
    cases = report["cases"]
    if type(cases) is not list or len(cases) != len(CASES):
        raise ValueError("invalid network case count")
    for case, identity in zip(cases, CASES):
        if (type(case) is not dict or set(case) != {"id", "status"}
                or case["id"] != identity or type(case["status"]) is not str
                or case["status"] not in EXIT):
            raise ValueError("invalid network case")
    if report["status"] != max((case["status"] for case in cases), key=EXIT.__getitem__):
        raise ValueError("inconsistent network status")
    return report


def counts(report):
    statuses = [case["status"] for case in validate(report)["cases"]]
    return {"tests": len(statuses), "passed": statuses.count("pass"),
            "failed": statuses.count("fail") + statuses.count("error"), "skipped": 0}


def section(report, index, metric_cards):
    validate(report)
    rows = "".join(
        f'<tr><th scope="row">{CASES[case["id"]]}</th><td><span class="state {case["status"]}">{case["status"].upper()}</span></td></tr>'
        for case in report["cases"])
    status = report["status"]
    label = f"Run {index} loopback fault checks"
    return f"""<section id="run-{index}" class="report-section">
<div class="hero"><h2>Run {index} · {TITLE}</h2><span class="state {status}">{status.upper()}</span></div>
<p>Synthetic HTTP client on loopback only; not production consumer or device acceptance. Execution errors count as non-passing checks.</p>
<div class="metrics">{metric_cards(counts(report))}</div>
<div class="lab-table" tabindex="0" role="region" aria-label="{label}"><table aria-label="{label}"><thead><tr><th scope="col">Fault and recovery</th><th scope="col">Result</th></tr></thead><tbody>{rows}</tbody></table></div>
</section>"""
