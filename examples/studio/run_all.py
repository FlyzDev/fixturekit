"""Execute the fixed Studio test catalog in separate uv environments."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import shutil
import time
import sys
import tempfile

from .collect_reports import SCOPES, EXIT, collect
from .render_report import read_report

ROOT = Path(__file__).resolve().parents[2]
COSA_URL = "https://github.com/FlyzDev/cosa-ha.git"
COSA_REVISION = "31f009a26f9fb556cd7de8e6a3b1716c8e1334a3"


class ExecutionError(ValueError):
    """A fixed, non-sensitive diagnostic for an incomplete observation."""


def preflight(scope):
    if scope not in SCOPES:
        raise ValueError("unknown scope")
    checks = []
    for tool in ("git", "uv"):
        available = shutil.which(tool) is not None
        checks.append({"check": tool, "status": "pass" if available else "missing"})
    required = []
    if scope in ("all", "climate"):
        required.append("examples/scenario/requirements-lab.txt")
    if scope in ("all", "consumers"):
        required.append("examples/diff/requirements.txt")
    checks.append({"check": "requirements", "status": "pass" if all(
        (ROOT / path).is_file() for path in required) else "missing"})
    return {"scope": scope, "status": "pass" if all(c["status"] == "pass" for c in checks)
            else "error", "checks": checks,
            "note": "Local prerequisites only; Python downloads, dependency resolution and network access are not tested."}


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
            raise ExecutionError("consumer-setup-failed")
    rev = subprocess.run(["git", "-C", str(directory), "rev-parse", "HEAD"],
                         cwd=ROOT, env=env, capture_output=True, text=True,
                         timeout=10, check=True)
    if rev.stdout.strip() != COSA_REVISION:
        raise ExecutionError("consumer-revision-mismatch")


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
    try:
        report = read_report(path)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        raise ExecutionError("missing-or-invalid-report") from None
    observed_id = report.get("consumer", report.get("scenario"))
    if observed_id != identity or code != EXIT[report["status"]]:
        raise ExecutionError("child-result-mismatch")
    return report


def run(scope, output_dir, *, progress=None):
    if scope not in SCOPES:
        raise ValueError("unknown scope")
    output = Path(output_dir)
    output.mkdir(exist_ok=False)
    reports = output / "reports"
    reports.mkdir()
    results = []
    paths = []
    for index, identity in enumerate(SCOPES[scope], 1):
        if progress:
            progress(f"[{index}/{len(SCOPES[scope])}] {identity}: starting")
        started = time.monotonic()
        try:
            with tempfile.TemporaryDirectory(prefix="fixturekit-unified-") as directory:
                report = execute(identity, Path(directory))
            path = reports / (identity + ".json")
            with path.open("x", encoding="utf-8") as handle:
                json.dump(report, handle, indent=2, sort_keys=True)
                handle.write("\n")
            paths.append(path)
            results.append({"id": identity, "status": report["status"], "report": True})
        except subprocess.TimeoutExpired:
            results.append({"id": identity, "status": "error", "report": False, "reason": "child-timeout"})
        except ExecutionError as exc:
            results.append({"id": identity, "status": "error", "report": False, "reason": str(exc)})
        except (OSError, ValueError, TypeError, KeyError, RecursionError, subprocess.SubprocessError):
            results.append({"id": identity, "status": "error", "report": False, "reason": "execution-or-output-error"})
        if progress:
            result = results[-1]
            detail = result.get("reason", result["status"])
            progress(f"[{index}/{len(SCOPES[scope])}] {identity}: {detail} ({time.monotonic() - started:.1f}s)")
    status = max((result["status"] for result in results), key=EXIT.__getitem__)
    collected = False
    if len(paths) == len(results):
        if progress:
            progress("Collecting validated reports")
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
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--check", action="store_true", help="Check local prerequisites without running tests")
    parser.add_argument("--quiet", action="store_true", help="Suppress progress on stderr")
    args = parser.parse_args(argv)
    checks = preflight(args.scope)
    if args.check:
        if args.output_dir:
            parser.error("--check does not create an output directory")
        print(json.dumps(checks, indent=2))
        return EXIT[checks["status"]]
    if args.output_dir is None:
        parser.error("--output-dir is required for execution")
    if checks["status"] != "pass":
        missing = ", ".join(c["check"] for c in checks["checks"] if c["status"] != "pass")
        print(f"Missing prerequisites: {missing}. Run with --check; see Studio README.", file=sys.stderr)
        return 2
    progress = None if args.quiet else lambda message: print(message, file=sys.stderr, flush=True)
    try:
        summary = run(args.scope, args.output_dir, progress=progress)
    except (OSError, ValueError, TypeError):
        print("Unified execution or output failed.", file=sys.stderr)
        return 2
    print(json.dumps(summary, indent=2))
    return EXIT[summary["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
