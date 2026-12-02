"""Execute the fixed Studio test catalog in separate uv environments."""
import argparse
import json
import io
import queue
import threading
import os
from pathlib import Path
import subprocess
import shutil
import time
import sys
import tempfile

from .collect_reports import SCOPES, EXIT, collect, create_output_directory, OutputDirectoryExists
from .render_report import MAX_BYTES, read_report

ROOT = Path(__file__).resolve().parents[2]
COSA_URL = "https://github.com/FlyzDev/cosa-ha.git"
COSA_REVISION = "31f009a26f9fb556cd7de8e6a3b1716c8e1334a3"
LOCKED = {
    "kasa-energy": ("3.13", "kasa-energy.txt", ("-m", "examples.diff.kasa.compatibility")),
    "kasa-network": ("3.12", "kasa-network.txt", ("examples/network-chaos/run_kasa_report.py",)),
}


class ExecutionError(ValueError):
    """A fixed, non-sensitive diagnostic for an incomplete observation."""


def supports_native_climate():
    # The pinned HA runner imports Unix-only fcntl and resource.
    return sys.platform != "win32"


def supports_native_network():
    return sys.platform in ("linux", "darwin")


def network_binary():
    raw = os.environ.get("FIXTUREKIT_TOXIPROXY", "")
    path = Path(raw)
    if not raw or not path.is_absolute() or not path.is_file() or not os.access(path, os.X_OK):
        return None
    return path


def preflight(scope):
    if scope not in SCOPES:
        raise ValueError("unknown scope")
    checks = []
    for tool in (("uv",) if scope in ("network", "kasa-network", "ha-network") else ("git", "uv")):
        available = shutil.which(tool) is not None
        checks.append({"check": tool, "status": "pass" if available else "missing"})
    required = []
    required.extend("requirements/locks/" + LOCKED[name][1]
                    for name in SCOPES[scope] if name in LOCKED)
    native_climate = supports_native_climate()
    if scope in ("all", "climate", "extended"):
        checks.append({"check": "native-climate-platform",
                       "status": "pass" if native_climate else "unsupported"})
        required.append("examples/scenario/requirements-lab.txt")
    if scope in ("all", "consumers", "extended"):
        required.append("examples/diff/requirements.txt")
    if scope in ("network", "kasa-network", "ha-network", "extended"):
        checks.append({"check": "native-network-platform",
                       "status": "pass" if supports_native_network() else "unsupported"})
        checks.append({"check": "toxiproxy-binary",
                       "status": "pass" if network_binary() is not None else "missing"})
        network_requirements = {"network": "examples/network-chaos/run_report.py",
                                "kasa-network": "examples/network-chaos/run_kasa_report.py",
                                "ha-network": "examples/ha-network/run_ha_report.py"}
        required.extend(network_requirements.values() if scope == "extended"
                        else (network_requirements[scope],))
    checks.append({"check": "requirements", "status": "pass" if all(
        (ROOT / path).is_file() for path in required) else "missing"})
    note = "Local prerequisites only; Python downloads, dependency resolution and network access are not tested."
    if scope in ("all", "climate", "extended") and not native_climate:
        note += " Native Windows cannot run the pinned Home Assistant climate lab. Use --scope consumers on Windows, or run the full catalog on Linux/macOS."
    if scope in ("network", "kasa-network", "ha-network", "extended"):
        note += " Linux/macOS only. Set FIXTUREKIT_TOXIPROXY to the absolute path of a trusted pinned executable; preflight does not authenticate or execute it."
    return {"scope": scope, "status": "pass" if all(c["status"] == "pass" for c in checks)
            else "error", "checks": checks, "note": note}


def environment(consumer=None):
    env = os.environ.copy()
    for name in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
        env.pop(name, None)
    if consumer is not None:
        env["PYTHONPATH"] = os.pathsep.join((str(ROOT), str(consumer)))
    return env


def command(args, cwd, env, stdout, timeout, *, merge_stderr=False):
    if stdout == subprocess.DEVNULL:
        return subprocess.run(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                              stdout=stdout, stderr=subprocess.DEVNULL,
                              timeout=timeout, check=False).returncode

    # The pipe reader holds at most MAX_BYTES + 1 bytes and owns the pipe.
    # A thread is used because Windows select() does not support pipe handles.
    deadline = time.monotonic() + timeout
    result = queue.Queue(maxsize=1)
    child = subprocess.Popen(args, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT if merge_stderr else subprocess.DEVNULL)

    def read():
        try:
            with child.stdout as pipe:
                data = pipe.read(MAX_BYTES + 1)
            result.put((data, None))
        except (OSError, ValueError) as exc:
            result.put((None, exc))

    reader = threading.Thread(target=read, daemon=True)
    try:
        reader.start()
        try:
            data, error = result.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            raise subprocess.TimeoutExpired(args, timeout) from None
        if error is not None:
            raise ExecutionError("child-output-read-failed") from None
        if len(data) > MAX_BYTES:
            raise ExecutionError("child-output-limit")
        code = child.wait(timeout=max(0, deadline - time.monotonic()))
        stdout.write(data)
        return code
    finally:
        if child.poll() is None:
            child.kill()
            child.wait(timeout=5)
        # A descendant may still own a pipe handle. Never wait indefinitely
        # for that reader; this is not process-tree isolation.
        if reader.ident is not None:
            reader.join(timeout=0.2)


def prepare_cosa(directory):
    env = environment()
    for args in (["git", "clone", "--quiet", COSA_URL, str(directory)],
                 ["git", "-C", str(directory), "checkout", "--quiet", "--detach", COSA_REVISION]):
        if command(args, ROOT, env, subprocess.DEVNULL, 120):
            raise ExecutionError("consumer-setup-failed")
    rev = io.BytesIO()
    if command(["git", "-C", str(directory), "rev-parse", "HEAD"],
               ROOT, env, rev, 10):
        raise ExecutionError("consumer-setup-failed")
    if rev.getvalue().strip() != COSA_REVISION.encode("ascii"):
        raise ExecutionError("consumer-revision-mismatch")


def prepare_locked(identity, scratch):
    version, filename, _ = LOCKED[identity]
    lock = ROOT / "requirements" / "locks" / filename
    if not lock.is_file():
        raise ExecutionError("locked-requirements-missing")
    directory = scratch / "locked-env"
    python = directory / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    env = environment()
    if command(["uv", "venv", "--python", version, str(directory)],
               ROOT, env, subprocess.DEVNULL, 120):
        raise ExecutionError("locked-environment-failed")
    if command(["uv", "pip", "sync", "--python", str(python), "--require-hashes",
                "--only-binary", ":all:", str(lock)],
               ROOT, env, subprocess.DEVNULL, 360):
        raise ExecutionError("locked-install-failed")
    return python


def invocation(identity, python=None):
    if identity in LOCKED:
        if python is None:
            raise ValueError("locked interpreter required")
        return [str(python), *LOCKED[identity][2]]
    prefix = ["uv", "run", "--no-project", "--python"]
    if identity in SCOPES["climate"]:
        return prefix + ["3.14", "--with-requirements", "examples/scenario/requirements-lab.txt",
                         "python", "-m", "examples.scenario.run_lab", "--scenario", identity]
    if identity == "network-chaos":
        return prefix + ["3.12", "--with", "iot-fixturekit==0.1.0a7",
                         "python", "examples/network-chaos/run_report.py"]
    if identity == "ha-network":
        return prefix + ["3.14", "--with", "iot-fixturekit==0.1.0a7",
                         "--with", "python-kasa==0.13.0", "--with", "homeassistant==2026.11.3",
                         "python", "examples/ha-network/run_ha_report.py"]
    if identity == "cosa":
        return prefix + ["3.14", "--with-requirements", "examples/diff/requirements.txt",
                         "--with", "homeassistant==2026.11.3",
                       "python", "-m", "examples.diff.cosa.compatibility"]
    raise ValueError("unknown report identity")


def execute(identity, scratch):
    consumer = None
    if identity == "cosa":
        consumer = scratch / "cosa-upstream"
        prepare_cosa(consumer)
    if identity in ("network-chaos", "kasa-network", "ha-network") and (not supports_native_network() or network_binary() is None):
        raise ExecutionError("network-prerequisite-missing")
    python = prepare_locked(identity, scratch) if identity in LOCKED else None
    path = scratch / "observation.json"
    with path.open("xb") as handle:
        code = command(invocation(identity, python), ROOT, environment(consumer), handle, 360)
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
    create_output_directory(output)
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
        if args.scope in ("network", "kasa-network", "ha-network") and any(c["status"] == "unsupported" for c in checks["checks"]):
            print("Network scope is currently limited to Linux and macOS.", file=sys.stderr)
            return 2
        if any(c["status"] == "unsupported" for c in checks["checks"]):
            print("Native Windows cannot run the pinned Home Assistant climate lab. Use --scope consumers on Windows, or run the full catalog on Linux/macOS.", file=sys.stderr)
            return 2
        missing = ", ".join(c["check"] for c in checks["checks"] if c["status"] != "pass")
        print(f"Missing prerequisites: {missing}. Run with --check; see Studio README.", file=sys.stderr)
        return 2
    progress = None if args.quiet else lambda message: print(message, file=sys.stderr, flush=True)
    try:
        summary = run(args.scope, args.output_dir, progress=progress)
    except OutputDirectoryExists:
        print("Output directory already exists. Choose a new --output-dir; previous reports were preserved.", file=sys.stderr)
        return 2
    except (OSError, ValueError, TypeError):
        print("Unified execution or output failed. Check the output location; a partial directory may remain.", file=sys.stderr)
        return 2
    if summary["collection_complete"]:
        if progress:
            progress("Dashboard ready: collection/dashboard.html inside your output directory.")
    else:
        print("Collection incomplete. Inspect execution.json and retained reports in your output directory; see Studio README.", file=sys.stderr)
    print(json.dumps(summary, indent=2))
    return EXIT[summary["status"]]


if __name__ == "__main__":
    raise SystemExit(main())
