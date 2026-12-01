"""Inventory publicly visible HA Core source paths; no device data is read."""
import argparse
import csv
import json
import subprocess
from collections import defaultdict
from pathlib import Path


def survey(paths):
    rows = defaultdict(lambda: {"diagnostics": False, "diagnostics_test": False,
                                "fixture_files": 0, "json_fixtures": 0,
                                "other_fixtures": 0})
    domains = {p.split("/")[2] for p in paths
               if p.startswith("homeassistant/components/") and p.count("/") == 3
               and p.endswith("/manifest.json")}
    for domain in domains:
        rows[domain]
    for path in paths:
        parts = path.split("/")
        if len(parts) < 4 or parts[2] not in domains:
            continue
        domain = parts[2]
        if parts[:2] == ["homeassistant", "components"]:
            if parts[3:] == ["diagnostics.py"]:
                rows[domain]["diagnostics"] = True
        elif parts[:2] == ["tests", "components"]:
            if parts[-1] == "test_diagnostics.py":
                rows[domain]["diagnostics_test"] = True
            if "fixtures" in parts[3:-1]:
                rows[domain]["fixture_files"] += 1
                suffix = Path(path).suffix.lower()
                if suffix in {".json", ".har", ".jsonl"}:
                    rows[domain]["json_fixtures"] += 1
                else:
                    rows[domain]["other_fixtures"] += 1
    return [{"domain": domain, **rows[domain]} for domain in sorted(domains)]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("core_repo")
    p.add_argument("output_dir")
    args = p.parse_args()
    repo = args.core_repo
    commit = subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip()
    paths = subprocess.check_output(["git", "-C", repo, "ls-tree", "-r", "--name-only", commit], text=True).splitlines()
    rows = survey(paths)
    both = [r for r in rows if r["diagnostics"] and r["fixture_files"]]
    ranked = sorted(both, key=lambda r: (-int(r["diagnostics_test"]), -r["json_fixtures"], -r["fixture_files"], r["domain"]))
    shortlist = ranked[:100]
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)
    for name, data in (("ha-core-inventory.csv", rows), ("ha-core-shortlist.csv", shortlist)):
        with (out / name).open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator=chr(10))
            writer.writeheader()
            writer.writerows(data)
    summary = {
        "commit": commit,
        "tree_paths": len(paths),
        "manifest_domains": len(rows),
        "diagnostics_domains": sum(r["diagnostics"] for r in rows),
        "diagnostics_test_domains": sum(r["diagnostics_test"] for r in rows),
        "fixture_domains": sum(bool(r["fixture_files"]) for r in rows),
        "diagnostics_and_fixtures": len(both),
        "diagnostics_and_json_fixtures": sum(bool(r["json_fixtures"]) for r in both),
        "shortlisted": len(shortlist),
        "selection": "diagnostics plus fixture directory, diagnostics tests first, then JSON/HAR/JSONL count, all fixture count, domain name",
        "limitation": "Path inventory only: not usage, demand, privacy, or maintainer acceptance evidence."
    }
    (out / "ha-core-summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(json.dumps(summary, indent=2))
    print("First 15:", [r["domain"] for r in shortlist[:15]])


if __name__ == "__main__":
    main()
