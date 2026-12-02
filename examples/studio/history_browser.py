"""Build a bounded offline browser for explicitly selected history snapshots."""
import html
from itertools import permutations
from pathlib import Path

from .collect_reports import SCOPES
from .compare_collections import compare_verified
from .comparison_view import render as render_comparison
from .history import entries, snapshot
from .verify_collection import verify_with_reports

MAX_BROWSER_SNAPSHOTS = 12


def build(root, scope, output):
    if scope not in SCOPES:
        raise ValueError("unsupported scope")
    selected = []
    for name in entries(root):
        result, reports = verify_with_reports(snapshot(root, name))
        if result["scope"] == scope:
            selected.append((name, result, reports))
            if len(selected) > MAX_BROWSER_SNAPSHOTS:
                raise ValueError("browser snapshot limit exceeded")
    if len(selected) < 2:
        raise ValueError("at least two same-scope snapshots required")
    output = Path(output)
    resolved = output.resolve()
    if Path(root).resolve() in (resolved, *resolved.parents):
        raise ValueError("output must be outside history")
    files = {}
    for (i, (baseline, a, old)), (j, (current, b, new)) in permutations(enumerate(selected, 1), 2):
        content = render_comparison(compare_verified(a, old, b, new))
        heading = '<p><a href="index.html">Back to snapshot selection</a></p>'
        heading += f'<p>Baseline: <code>{html.escape(baseline)}</code> · Current: <code>{html.escape(current)}</code></p>'
        files[f"compare-{i}-{j}.html"] = content.replace('<main id="top" tabindex="-1">', '<main id="top" tabindex="-1">' + heading, 1)
    groups = []
    for i, (name, result, _) in enumerate(selected, 1):
        options = []
        for j, (current, other, _) in enumerate(selected, 1):
            if i == j:
                continue
            count = other["totals"]
            options.append(f'<li><a href="compare-{i}-{j}.html">{html.escape(current)}</a> · {other["report_status"].upper()} · {count["passed"]}/{count["tests"]} recorded checks passed</li>')
        groups.append(f'<details><summary>Baseline: {html.escape(name)} · {result["report_status"].upper()}</summary>'
                      '<p>Select current snapshot:</p><ul>' + "".join(options) + '</ul></details>')
    index = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FixtureKit Studio · Snapshot selector</title>
<style>
:root{color-scheme:dark;--bg:#101419;--panel:#191f27;--line:#394452;--text:#eef2f7;--muted:#aebaca;--accent:#92d9ff}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}main{max-width:850px;margin:auto;padding:28px 20px}h1{font-size:clamp(28px,5vw,42px);line-height:1.2}p{color:var(--muted)}details{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin:12px 0;padding:16px;overflow-wrap:anywhere}summary{cursor:pointer;font-weight:650}a{color:var(--accent);text-underline-offset:3px}summary:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:3px}li{margin:8px 0}footer{border-top:1px solid var(--line);margin-top:24px;padding-top:12px;color:var(--muted)}@media(forced-colors:active){summary:focus-visible,a:focus-visible{outline-color:Highlight}}
</style></head><body><main><h1>Choose two saved snapshots</h1>
<p>Open a baseline, then select a different current snapshot. Comparisons were precomputed from verified collections in the same scope when this offline bundle was created.</p>
"""
    files["index.html"] = index + f'<p>Scope: {scope} · {len(selected)} snapshots</p>' + "".join(groups) + '<footer>Read-only static bundle. No scripts, server, verified chronology or execution provenance. Regenerate after history changes.</footer></main></body></html>'
    output.mkdir(exist_ok=False)
    # Index last: an interrupted export must not appear complete.
    for name, content in files.items():
        with (output / name).open("xb") as f:
            f.write(content.encode("utf-8"))
    return len(selected), len(files)-1
