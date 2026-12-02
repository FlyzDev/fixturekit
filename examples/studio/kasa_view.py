"""Offline viewer for the fixed python-kasa energy compatibility matrix."""
import html

if __package__:
    from .compatibility_view import CATEGORIES, counts
else:
    from compatibility_view import CATEGORIES, counts

TITLE = "Kasa energy compatibility"
VERSION = "0.13.0"
EXPECTED = {
    "unit-rename": ({"dictionary_item_added": 4, "dictionary_item_removed": 4}, "normalized", "accept"),
    "legacy-measurement": ({"values_changed": 1}, "normalized", "accept"),
    "scaled-measurement": ({"values_changed": 1}, "normalized", "accept"),
    "numeric-representation": ({"type_changes": 1}, "normalized", "accept"),
    "missing-current": ({"dictionary_item_removed": 1}, "normalized", "reject"),
    "null-current": ({"type_changes": 1}, "normalized", "reject"),
    "legacy-string": ({"type_changes": 1}, "invalid", "not-run"),
    "scaled-string": ({"type_changes": 1}, "error", "not-run"),
    "legacy-boolean": ({"type_changes": 1}, "invalid", "not-run"),
    "out-of-policy-range": ({"values_changed": 1}, "normalized", "reject"),
    "extra-field": ({"dictionary_item_added": 1}, "normalized", "accept"),
    "conflicting-units": ({"dictionary_item_added": 1}, "normalized", "accept"),
}


def validate(report):
    if type(report) is not dict or set(report) != {
        "schema_version", "consumer", "version", "status", "summary", "cases"
    }:
        raise ValueError("invalid energy compatibility report")
    if (type(report["schema_version"]) is not int or report["schema_version"] != 1
            or report["consumer"] != "kasa-energy" or report["version"] != VERSION):
        raise ValueError("unsupported energy compatibility report")
    rows = report["cases"]
    if type(rows) is not list or len(rows) != len(EXPECTED):
        raise ValueError("incomplete energy compatibility matrix")
    for row, case in zip(rows, EXPECTED):
        if type(row) is not dict or set(row) != {
            "case", "differences", "normalization", "projection", "matches_expected"
        } or row["case"] != case:
            raise ValueError("invalid energy compatibility case")
        diff = row["differences"]
        if (type(diff) is not dict or not set(diff).issubset(CATEGORIES)
                or any(type(n) is not int or not 1 <= n <= 10000 for n in diff.values())
                or sum(diff.values()) > 10000):
            raise ValueError("invalid difference counts")
        outcome, projection = row["normalization"], row["projection"]
        if (outcome not in ("normalized", "invalid", "error")
                or projection not in ("accept", "reject", "filtered", "not-run")
                or (outcome == "normalized") == (projection == "not-run")
                or type(row["matches_expected"]) is not bool):
            raise ValueError("invalid energy compatibility outcome")
        if row["matches_expected"] and (diff, outcome, projection) != EXPECTED[case]:
            raise ValueError("inconsistent expected match")
    summary = {
        "cases": len(rows), "matched": sum(r["matches_expected"] for r in rows),
        "normalized": sum(r["normalization"] == "normalized" for r in rows),
        "invalid": sum(r["normalization"] == "invalid" for r in rows),
        "conversion_errors": sum(r["normalization"] == "error" for r in rows),
        "projection_rejected": sum(r["projection"] == "reject" for r in rows),
        "projection_filtered": sum(r["projection"] == "filtered" for r in rows),
        "projection_not_run": sum(r["projection"] == "not-run" for r in rows),
    }
    supplied = report["summary"]
    if (type(supplied) is not dict or set(supplied) != set(summary)
            or any(type(n) is not int for n in supplied.values()) or supplied != summary):
        raise ValueError("inconsistent energy summary")
    if report["status"] != ("pass" if summary["matched"] == len(rows) else "fail"):
        raise ValueError("inconsistent energy status")
    return report


def section(report, index, metric_cards):
    validate(report)
    rows = []
    for row in report["cases"]:
        diff = ", ".join(f"{CATEGORIES[k]}: {n}" for k, n in sorted(row["differences"].items())) or "None"
        verdict = "match" if row["matches_expected"] else "mismatch"
        style = "pass" if row["matches_expected"] else "fail"
        expectation = ""
        if not row["matches_expected"]:
            expected_diff, expected_outcome, expected_policy = EXPECTED[row["case"]]
            if isinstance(expected_diff, str):
                expected_diff = {expected_diff: 1}
            expected_label = ", ".join(f"{CATEGORIES[k]}: {n}" for k, n in sorted(expected_diff.items()))
            expectation = (f'<span class="expected">Expected: {html.escape(expected_label)} · '
                           f'{expected_outcome.title()} · {expected_policy.replace("-", " ").title()}</span>')
        rows.append(f'<tr><th scope="row">{html.escape(row["case"].replace("-", " "))}</th>'
                    f'<td>{html.escape(diff)}</td><td>{row["normalization"].title()}</td>'
                    f'<td>{row["projection"].replace("-", " ").title()}</td>'
                    f'<td><span class="state {style}">{verdict.upper()}</span>{expectation}</td></tr>')
    summary = report["summary"]
    metrics = metric_cards({"normalized": summary["normalized"], "invalid": summary["invalid"],
                            "conversion errors": summary["conversion_errors"],
                            "policy rejects": summary["projection_rejected"]})
    return f"""<section id="run-{index}" class="report-section" tabindex="-1" aria-labelledby="run-title-{index}">
<div class="hero"><h2 id="run-title-{index}">Run {index} · {TITLE}</h2><span class="state {report["status"]}">{report["status"].upper()}</span></div>
<p>python-kasa {VERSION} · {summary["projection_not_run"]} policy checks not run · {summary["projection_filtered"]} filtered</p>
<p>Expected invalid values and conversion errors are matched observations, not successful device operations. A mismatch can indicate a normalized-value difference.</p>
<div class="metrics">{metrics}</div>
<p class="scroll-hint" id="scroll-hint-{index}">Scroll the table horizontally if columns are hidden. Keyboard: focus the table region, then use the arrow keys.</p>
<div class="table-scroll" tabindex="0" aria-describedby="scroll-hint-{index}" role="region" aria-label="Run {index} Kasa energy compatibility matrix"><table aria-label="Run {index} Kasa energy compatibility matrix"><thead><tr><th scope="col">Case</th><th scope="col">Difference</th><th scope="col">Normalization</th><th scope="col">Policy</th><th scope="col">Expectation</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</section>"""
