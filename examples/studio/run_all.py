"""Execute the fixed Studio test catalog in separate uv environments."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .collect_reports import SCOPES, EXIT, collect
from .render_report import read_report

ROOT = Path(__file__).resolve().parents[2]
COSA_URL = "https://github.com/FlyzDev/cosa-ha.git"
COSA_REVISION = "31f009a26f9fb556cd7de8e6a3b1716c8e1334a3"


def environment(consumer=None):
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
        env.pop(name, None)
    if consumer is not None:
        env["PYTHONPATH"] = os.pathsep.join((str(ROOT), str(consumer)))
    return env


def command(args, cwd, env, stdout, timeout):
    return subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=stdout, stderr=subprocess.DEVNULL,
                          timeout=timeout, check=False).returncode


def prepare_cosa(directory):
    env = environment()
    for args in (["git", "clone", "--quiet", COSA_URL, str(directory)],
                 ["git", "-C", str(directory), "checkout", "--quiet", "--detach", COSA_REVISION]):
        if command(args, ROOT, env, subprocess.DEVNULL, 120):
            raise ValueError("consumer setup failed")
    rev = subprocess.run(["git", "-C", str(directory), "rev-parse", "HEAD"],
                         cwd=ROOT, env=env, capture_output=True, text=True,
                         timeout=10, check=True)
    if rev.stdout.strip() != COSA_REVISION:
        raise ValueError("unexpected consumer revision")


def invocation(identity):
    prefix = ["uv", "run", "--no-project", "--python"]
    if identity in SCOPES["climate"]:
        return prefix + ["3.14", "--with-requirements", "examples/scenario/requirements-lab.txt",
                         "python", "-m", "examples.scenario.run_lab", "--scenario", identity]
    base = prefix + ["3.13", "--with-requirements", "examples/diff/requirements.txt"]
    if identity == "cosa":
        return base + ["--with", "homeassistant==2025.12.5",
                       "python", "-m", "examples.diff.cosa.compatibility"]
    if identity == "kasa-energy":
        return base + ["--with", "python-kasa==0.13.0",
                       "python", "-m", "examples.diff.kasa.compatibility"]
    raise ValueError("unknown report identity")


def execute(identity, scratch):
    consumer = None
    if identity == "cosa":
        consumer = scratch / "cosa-upstream"
        prepare_cosa(consumer)
    path = scratch / "observation.json"
    with path.open("xb") as handle:
        code = command(invocation(identity), ROOT, environment(consumer), handle, 360)
    report = read_report(path)
    observed_id = report.get("consumer", report.get("scenario"))
    if observed_id != identity or code != EXIT[report["status"]]:
        raise ValueError("inconsistent child result")
    return report


def run(scope, output_dir):
    if scope not in SCOPES:
        raise ValueError("unknown scope")
    output = Path(output_dir)
    output.mkdir(exist_ok=False)
    reports = output / "reports"
    reports.mkdir()
    results = []
    paths = []
    for identity in SCOPES[scope]:
        try:
            with tempfile.TemporaryDirectory(prefix="fixturekit-unified-") as directory:
                report = execute(identity, Path(directory))
            path = reports / (identity + ".json")
            with path.open("x", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2, sort_keys=True)
                handle.write("\n")
            paths.append(path)
            results.append({"id": identity, "status": report["status"], "report": True})
        except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
            results.append({"id": identity, "status": "error", "report": False})
    status = max((result["status"] for result in results), key=EXIT.__getitem__)
    collected = False
    if len(paths) == len(results):
        try:
            manifest = collect(paths, output / "collection", scope)
            if manifest["status"] != status:
                raise ValueError("inconsistent collection status")
            collected = True
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            status = "error"
    summary = {"schema_version": 1, "scope": scope, "status": status,
               "results": results, "collection_complete": collected}
    with (output / "execution.json").open("x", encoding="utf-8") as handle:
        json.dump(summary, handle, indent=2, sort_keys=True)
        handle.write("\n")
    return summary


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", choices=SCOPES, default="all")
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        summary = run(args.scope, args.output_dir)
    except (OSError, ValueError, TypeError):
        print("Unified execution or output failed.", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return EXIT[summary["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
