"""Map shortlist domains to manifest-declared packages at a fixed Core commit."""
import argparse
import csv
import json
import re
import subprocess
from pathlib import Path


def normalize(requirement):
    match = re.match(r"^\s*([A-Za-z0-9][A-Za-z0-9_.-]*)", requirement)
    if not match:
        raise ValueError("Unrecognized requirement syntax")
    return re.sub(r"[-_.]+", "-", match.group(1)).lower()


def map_rows(shortlist, core):
    result = []
    for row in shortlist:
        domain = row["domain"]
        manifest = json.loads((core / "homeassistant/components" / domain / "manifest.json").read_text())
        if manifest["domain"] != domain:
            raise ValueError("Manifest domain mismatch")
        requirements = manifest.get("requirements", [])
        if not requirements:
            result.append({"domain": domain, "package": "", "requirement": "",
                           "json_fixtures": row["json_fixtures"]})
        for req in requirements:
            result.append({"domain": domain, "package": normalize(req), "requirement": req,
                           "json_fixtures": row["json_fixtures"]})
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("core", type=Path)
    p.add_argument("research", type=Path)
    args = p.parse_args()
    expected = json.loads((args.research / "ha-core-summary.json").read_text())["commit"]
    commit = subprocess.check_output(["git", "-C", str(args.core), "rev-parse", "HEAD"], text=True).strip()
    if commit != expected:
        raise SystemExit("Core commit mismatch")
    # Manifests must be unchanged from the pinned tree.
    subprocess.run(["git", "-C", str(args.core), "diff", "--quiet", "HEAD", "--",
                    "homeassistant/components"], check=True)
    with (args.research / "ha-core-shortlist.csv").open() as handle:
        rows = map_rows(list(csv.DictReader(handle)), args.core)
    with (args.research / "ha-core-dependencies.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["domain", "package", "requirement", "json_fixtures"],
                                lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps({"domains": len({r["domain"] for r in rows}),
                      "requirement_rows": sum(bool(r["package"]) for r in rows),
                      "unique_packages": len({r["package"] for r in rows if r["package"]}),
                      "domains_without_requirements": sum(not r["package"] for r in rows)}, indent=2))


if __name__ == "__main__":
    main()
