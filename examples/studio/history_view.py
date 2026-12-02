"""Render verified local history as an offline, read-only HTML index."""
import html

from .collect_reports import SCOPES


def render(entries):
    """Accept entries produced by history.list_snapshots, not arbitrary JSON."""
    e = lambda value: html.escape(str(value), quote=True)
    sections = []
    for scope in SCOPES:
        rows = [entry for entry in entries if entry["scope"] == scope]
        if not rows:
            continue
        body = []
        for entry in rows:
            totals = entry["totals"]
            status = entry["status"]
            body.append(
                f'<tr><th scope="row"><code>{e(entry["name"])}</code></th>'
                f'<td class="{e(status)}">{e(status.upper())}</td>'
                f'<td>{totals["passed"]}/{totals["tests"]}</td>'
                f'<td>{totals["failed"]}</td><td>{totals["skipped"]}</td>'
                f'<td><code class="digest">{e(entry["manifest_sha256"])}</code></td></tr>')
        sections.append(f'<section aria-labelledby="scope-{e(scope)}">'
                        f'<h2 id="scope-{e(scope)}">{e(scope)} · {len(rows)} snapshots</h2>'
                        f'<div class="scroll" role="region" aria-label="{e(scope)} snapshots" tabindex="0">'
                        '<table><thead><tr><th scope="col">Name</th><th scope="col">Status</th>'
                        '<th scope="col">Passed / recorded</th><th scope="col">Failed</th>'
                        '<th scope="col">Skipped</th><th scope="col">Manifest SHA-256</th>'
                        f'</tr></thead><tbody>{"".join(body)}</tbody></table></div></section>')
    content = "".join(sections) or "<p>No saved snapshots.</p>"
    count = len(entries)
    passing = sum(entry["status"] == "pass" for entry in entries)
    # Do not interpolate paths or shell commands containing user-controlled text.
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>FixtureKit Studio · Local history</title>
<style>
:root{{color-scheme:dark;--bg:#101419;--panel:#191f27;--line:#394452;--text:#eef2f7;--muted:#aebaca;--accent:#92d9ff;--good:#8be3ba;--bad:#ffc0b4}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}}main{{max-width:1120px;margin:auto;padding:32px 24px}}h1{{font-size:clamp(28px,5vw,42px);line-height:1.2}}h2{{font-size:22px}}p{{color:var(--muted)}}.eyebrow{{font-size:13px;color:var(--accent);letter-spacing:1px;text-transform:uppercase}}.cards{{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px}}.card{{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:16px;min-width:0}}.card strong{{display:block;font-size:26px}}.card span{{color:var(--muted)}}.pass{{color:var(--good);font-weight:650}}.fail,.error{{color:var(--bad);font-weight:650}}.scroll{{overflow-x:auto;max-width:100%;border:1px solid var(--line);border-radius:8px}}table{{border-collapse:collapse;width:100%;min-width:780px;text-align:left}}th,td{{padding:12px;border-bottom:1px solid var(--line);vertical-align:top}}thead th{{font-size:13px;color:var(--muted)}}.digest{{font-size:12px;overflow-wrap:anywhere;display:block;max-width:24ch}}.scroll:focus-visible{{outline:3px solid var(--accent);outline-offset:3px}}section{{margin:24px 0}}pre{{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--panel);padding:16px;border-radius:8px}}footer{{color:var(--muted);border-top:1px solid var(--line);padding-top:12px;font-size:14px}}
@media(max-width:480px){{main{{padding:18px 12px}}.cards{{grid-template-columns:1fr}}}}
@media(forced-colors:active){{.scroll:focus-visible{{outline-color:Highlight}}}}
@media print{{:root{{color-scheme:light;--bg:#fff;--panel:#fff;--line:#999;--text:#111;--muted:#333;--good:#12613c;--bad:#9b2418}}main{{padding:0}}.scroll{{overflow:visible}}table{{min-width:0}}tr,.card{{break-inside:avoid}}}}
</style></head><body><main>
<p class="eyebrow">FixtureKit Studio / offline history</p><h1>Saved test snapshots</h1>
<p>Every displayed snapshot was verified when this index was generated. Names are sorted lexically within each scope, not by execution time.</p>
<div class="cards"><div class="card"><span>Saved snapshots</span><strong>{count}</strong></div><div class="card"><span>Passing snapshots</span><strong>{passing}</strong></div><div class="card"><span>Non-passing snapshots</span><strong>{count-passing}</strong></div></div>
<p>On narrow screens, focus a table and use the arrow keys to scroll. Choose two names from the same scope for a comparison.</p>
{content}
<h2>Compare a baseline and current snapshot</h2>
<p>Use the same history directory and substitute the two saved names in the local command. The generated index does not execute commands or select a baseline automatically.</p>
<pre>python -m examples.studio.history --history HISTORY compare BASELINE CURRENT --format html --output comparison.html</pre>
<footer>Read-only snapshot of the index, not a live database. Integrity is not execution provenance. Regenerate after adding snapshots. No raw logs, source paths, network requests or scripts.</footer>
</main></body></html>"""
