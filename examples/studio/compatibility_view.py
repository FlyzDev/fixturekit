"""Offline, standard-library-only validation and display of Cosa matrix v1."""
import html

REVISION = "31f009a26f9fb556cd7de8e6a3b1716c8e1334a3"
TITLE = "Cosa compatibility"
# Fixed report vocabulary, not executable consumer code.
EXPECTED = {
    "measurement-change": ("values_changed", "accept", "accept"),
    "numeric-representation": ("type_changes", "accept", "accept"),
    "string-temperature": ("type_changes", "reject", "reject"),
    "boolean-temperature": ("type_changes", "reject", "reject"),
    "missing-temperature": ("dictionary_item_removed", "reject", "reject"),
    "missing-humidity": ("dictionary_item_removed", "accept", "reject"),
    "null-humidity": ("type_changes", "accept", "reject"),
    "unknown-mode": ("values_changed", "accept", "reject"),
    "integer-mode": ("type_changes", "reject", "reject"),
    "different-identity": ("values_changed", "reject", "reject"),
    "out-of-policy-range": ("values_changed", "accept", "reject"),
    "extra-field": ("dictionary_item_added", "accept", "filtered"),
}
CATEGORIES = {
    "values_changed": "Value change",
    "type_changes": "Type change",
    "dictionary_item_removed": "Field removed",
    "dictionary_item_added": "Field added",
    "iterable_item_added": "Array item added",
    "iterable_item_removed": "Array item removed",
}


def validate(report):
    if type(report) is not dict or set(report) != {
        "schema_version", "consumer", "revision", "status", "summary", "cases"
    }:
        raise ValueError("invalid compatibility report")
    if (type(report["schema_version"]) is not int or report["schema_version"] != 1
            or report["consumer"] != "cosa" or report["revision"] != REVISION):
        raise ValueError("unsupported compatibility report")
    rows = report["cases"]
    if type(rows) is not list or len(rows) != len(EXPECTED):
        raise ValueError("incomplete compatibility matrix")
    for row, case in zip(rows, EXPECTED):
        if type(row) is not dict or set(row) != {
            "case", "differences", "parser", "projection", "matches_expected"
        } or row["case"] != case:
            raise ValueError("invalid compatibility case")
        diff = row["differences"]
        if (type(diff) is not dict or not set(diff).issubset(CATEGORIES)
                or any(type(n) is not int or not 1 <= n <= 10000 for n in diff.values())
                or sum(diff.values()) > 10000):
            raise ValueError("invalid difference counts")
        if (row["parser"] not in ("accept", "reject")
                or row["projection"] not in ("accept", "reject", "filtered")
                or type(row["matches_expected"]) is not bool):
            raise ValueError("invalid compatibility outcome")
        category, parser, projection = EXPECTED[case]
        if row["matches_expected"] and (
            diff != {category: 1} or row["parser"] != parser or row["projection"] != projection
        ):
            raise ValueError("inconsistent expected match")
        # A false flag can also mean a normalized value assertion failed.
    summary = {
        "cases": len(rows), "matched": sum(r["matches_expected"] for r in rows),
        "parser_rejected": sum(r["parser"] == "reject" for r in rows),
        "projection_rejected": sum(r["projection"] == "reject" for r in rows),
        "projection_filtered": sum(r["projection"] == "filtered" for r in rows),
    }
    supplied = report["summary"]
    if (type(supplied) is not dict or set(supplied) != set(summary)
            or any(type(n) is not int for n in supplied.values()) or supplied != summary):
        raise ValueError("inconsistent compatibility summary")
    if report["status"] != ("pass" if summary["matched"] == len(rows) else "fail"):
        raise ValueError("inconsistent compatibility status")
    return report


def counts(report):
    summary = report["summary"]
    return {"tests": summary["cases"], "passed": summary["matched"],
            "failed": summary["cases"] - summary["matched"], "skipped": 0}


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
                    f'<td>{html.escape(diff)}</td><td>{row["parser"].title()}</td>'
                    f'<td>{row["projection"].title()}</td>'
                    f'<td><span class="state {style}">{verdict.upper()}</span>{expectation}</td></tr>')
    summary = report["summary"]
    metrics = metric_cards({"cases": summary["cases"], "matched": summary["matched"],
                            "parser rejects": summary["parser_rejected"],
                            "policy rejects": summary["projection_rejected"]})
    return f"""<section id="run-{index}" class="report-section" tabindex="-1" aria-labelledby="run-title-{index}">
<div class="hero"><h2 id="run-title-{index}">Run {index} · {TITLE}</h2><span class="state {report["status"]}">{report["status"].upper()}</span></div>
<p>Consumer revision <code>{REVISION[:7]}</code> · {summary["projection_filtered"]} filtered case(s)</p>
<p>Expected rejection is a successful observation, not a failed test. A mismatch may also indicate an unexpected normalized value.</p>
<div class="metrics">{metrics}</div>
<p class="scroll-hint" id="scroll-hint-{index}">Scroll the table horizontally if columns are hidden. Keyboard: focus the table region, then use the arrow keys.</p>
<div class="table-scroll" tabindex="0" aria-describedby="scroll-hint-{index}" role="region" aria-label="Run {index} Cosa compatibility matrix"><table aria-label="Run {index} Cosa compatibility matrix"><thead><tr><th scope="col">Case</th><th scope="col">Difference</th><th scope="col">Parser</th><th scope="col">Policy</th><th scope="col">Expectation</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
</section>"""
