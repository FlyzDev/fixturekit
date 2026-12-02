"""Run the isolated, audited TP-Link research pilot in disposable scratch."""
import argparse
import hashlib
import re
from importlib.metadata import PackageNotFoundError, version
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from audit_dependency_lock import INVENTORY, assess, canonical, inventory_entries
from child_environment import child_environment
from summarize_tplink_trial import summarize
from tplink_research_manifest import snapshot, write_manifest
from tplink_trace import NAME as TRACE_NAME, load as load_trace
from verify_tplink_research import INPUTS, LOCK, STABLE_LOCK, STABLE_VERSIONS, git_bytes, locked_inventory

ROOT = Path(__file__).resolve().parents[1]
PILOT = ROOT / "examples/tplink-lifecycle"


def preflight():
    if sys.platform not in ("linux", "darwin") or sys.version_info[:2] != (3, 14) or sys.version_info < (3, 14, 2):
        raise ValueError("Linux/macOS with Python 3.14.2+ within 3.14 required")
    for tool in ("uv", "git", "cc"):
        if not shutil.which(tool):
            raise ValueError("missing required tool: " + tool)
    if subprocess.check_output(["uv", "--version"], env=child_environment(),
                               text=True, timeout=15).split()[1] != "0.13.12":
        raise ValueError("uv 0.13.12 required")
    try:
        audit_version = version("pip-audit")
    except PackageNotFoundError as exc:
        raise ValueError("pip-audit 2.10.1 required") from exc
    if audit_version != "2.10.1":
        raise ValueError("pip-audit 2.10.1 required")


def lifecycle_environment(source, home):
    """The loopback-only test does not need host tokens, proxies or agents."""
    keep = {"PATH", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TMPDIR", "TMP", "TEMP"}
    env = {k: v for k, v in source.items() if k in keep}
    env.update(HOME=str(home), XDG_CONFIG_HOME=str(home / "config"),
               XDG_CACHE_HOME=str(home / "cache"), XDG_DATA_HOME=str(home / "data"),
               PYTHONNOUSERSITE="1", UV_NO_CONFIG="1",
               PYTEST_DISABLE_PLUGIN_AUTOLOAD="1")
    return env


def lifecycle_command(python, junit):
    # Home Assistant must initialize its httpx alias before other plugins.
    # Load only the fixtures needed by this fixed test, in a fixed order.
    return [python, "-c", "import homeassistant; import pytest; raise SystemExit(pytest.main())",
            "-p", "pytest_homeassistant.bootstrap", "-p", "pytest_asyncio.plugin",
            "-p", "pytest_socket", "--asyncio-mode=auto",
            "-o", "asyncio_default_fixture_loop_scope=function",
            "-q", PILOT / "test_tplink_lifecycle.py", "--junitxml", junit]


def check_research_inputs(initial, *, stable=False):
    """Reject source drift and stale direct pins before native build work."""
    revision = initial["revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("invalid research revision")
    for name, expected in initial["source_sha256"].items():
        if hashlib.sha256(git_bytes(revision, name)).hexdigest() != expected:
            raise ValueError("research source differs from committed revision")
    for name in INPUTS:
        if (ROOT / name).read_bytes() != git_bytes(revision, name):
            raise ValueError("HA toolchain source differs from committed revision")
    lock = (ROOT / (STABLE_LOCK if stable else LOCK)).read_bytes()
    check_direct_inputs((PILOT / ("requirements-stable.in" if stable else "requirements-beta.in")).read_text(encoding="utf-8"), lock)
    if stable and any(locked_inventory(lock, sys.platform).get(k) != v for k, v in STABLE_VERSIONS.items()):
        raise ValueError("unexpected stable version lock")


def check_direct_inputs(source, lock):
    expected = locked_inventory(lock, sys.platform)
    seen = set()
    for line in source.splitlines():
        if not line or line.startswith("#"):
            continue
        match = re.fullmatch(r"([A-Za-z0-9_.-]+)(?:\[[A-Za-z0-9_,-]+\])?==([^\s;]+)", line)
        if not match:
            raise ValueError("unsupported direct research pin")
        name, version = match.groups()
        name = canonical(name)
        if name in seen or expected.get(name) != version:
            raise ValueError("direct research pin differs from lock")
        seen.add(name)
    if not seen:
        raise ValueError("empty direct research pins")


def check_installed_inventory(inventory, lock):
    if inventory_entries(inventory) != locked_inventory(lock, sys.platform):
        raise ValueError("installed inventory differs from active lock")


def run(output, *, stable=False):
    preflight()
    output = Path(output).resolve()
    if output.exists():
        raise FileExistsError("output directory already exists")
    initial = snapshot(stable=True) if stable else snapshot()
    if stable:
        check_research_inputs(initial, stable=True)
    else:
        check_research_inputs(initial)
    output.mkdir(exist_ok=False)
    env = {k: v for k, v in child_environment().items()
           if not k.upper().startswith("PYTEST_")}
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    stage = "build"
    result = {"status": "error", "scope": "research-only-tplink-switch"}

    def command(args, seconds, *, cwd=ROOT, stdout=None, check=True, child_env=None):
        return subprocess.run([str(a) for a in args], cwd=cwd, env=env if child_env is None else child_env,
                              timeout=seconds, stdout=stdout, check=check)

    try:
        with tempfile.TemporaryDirectory(prefix="fixturekit-tplink-research-") as directory:
            root = Path(directory)
            base, jpeg, prepared = (root / name for name in ("ha", "jpeg", "prepared"))
            command([sys.executable, ROOT / "scripts/probe_ha_wheels.py",
                     "--output-dir", base], 900)
            shutil.copyfile(base / "toolchain-evidence.json", output / "ha-toolchain-evidence.json")
            command([sys.executable, ROOT / "scripts/build_pyturbojpeg_wheel.py",
                     "--download", "--output-dir", jpeg], 480)
            command([sys.executable, ROOT / "scripts/prepare_tplink_candidate.py",
                     "--ha-probe", base, "--jpeg-build", jpeg, "--output-dir", prepared,
                     *(["--stable"] if stable else [])], 60)
            for name in ("build-evidence.json", "tplink.txt"):
                shutil.copyfile(prepared / name, output / name)

            stage = "install"
            python = root / "env/bin/python"
            command(["uv", "venv", "--python", sys.executable, root / "env"], 120)
            command(["uv", "pip", "sync", "--python", python, "--require-hashes",
                     "--only-binary", ":all:", "--find-links", prepared / "wheels",
                     prepared / "tplink.txt"], 360)
            stage = "inventory"
            with (output / "inventory.txt").open("w", encoding="utf-8") as handle:
                command([python, "-c", INVENTORY], 30, stdout=handle)
            inventory = (output / "inventory.txt").read_text(encoding="utf-8")
            check_installed_inventory(inventory, (prepared / "tplink.txt").read_bytes())
            stage = "audit"
            scan = command([sys.executable, "-m", "pip_audit", "--disable-pip",
                            "--no-deps", "-r", output / "inventory.txt", "-f", "json",
                            "-o", output / "advisories.json", "--timeout", "15"],
                           360, check=False)
            audit = assess(inventory,
                           json.loads((output / "advisories.json").read_text()))
            result["audit"] = audit
            if scan.returncode or audit["affected"]:
                return 2

            stage = "lifecycle"
            junit = root / "result.xml"
            home = root / "test-home"
            home.mkdir()
            trace = root / TRACE_NAME
            test_env = lifecycle_environment(env, home)
            test_env["FIXTUREKIT_TPLINK_TRACE"] = str(trace)
            if stable:
                test_env["FIXTUREKIT_TPLINK_STABLE"] = "1"
            try:
                code = command(lifecycle_command(python, junit), 180,
                               cwd=PILOT, check=False,
                               child_env=test_env).returncode
            except subprocess.TimeoutExpired:
                code = 124
            lifecycle = summarize(junit, code)
            (output / "lifecycle.json").write_text(json.dumps(lifecycle, indent=2) + "\n")
            if lifecycle["status"] != "pass":
                return code or 2
            (output / TRACE_NAME).write_bytes(load_trace(trace))
            result["status"] = "pass"
            return 0
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        result["error_type"] = type(exc).__name__
        return 2
    finally:
        result["stage"] = stage
        execution = output / "execution.json"
        execution.write_text(json.dumps(result, indent=2) + "\n")
        if result["status"] == "pass":
            try:
                if stable:
                    write_manifest(output, initial, stable=True)
                else:
                    write_manifest(output, initial)
            except (OSError, ValueError, subprocess.SubprocessError):
                result["status"] = "error"
                result["stage"] = "manifest"
                execution.write_text(json.dumps(result, indent=2) + "\n")
                raise ValueError("research manifest creation failed") from None
        print(json.dumps(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--stable", action="store_true")
    args = parser.parse_args()
    try:
        return run(args.output_dir, stable=args.stable)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
