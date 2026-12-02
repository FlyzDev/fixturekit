"""Install and audit a fixed experimental environment without modifying the host."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

if __package__:
    from .child_environment import child_environment
else:
    from child_environment import child_environment

ROOT = Path(__file__).resolve().parents[1]
PYTHON = {"network-chaos": (3, 12), "replay": (3, 12), "kasa-energy": (3, 13), "kasa-network": (3, 12)}
DIRECT_INPUTS = {
    "network-chaos": (None, ("iot-fixturekit==0.1.0a8",)),
    "replay": ("examples/replay/requirements.txt", ()),
    "kasa-energy": ("examples/diff/requirements.txt", ("python-kasa==0.13.0",)),
    "kasa-network": (None, ("iot-fixturekit==0.1.0a8", "python-kasa==0.13.0")),
}
INVENTORY = (
    'import importlib.metadata as m; '
    'print("\\n".join(sorted(d.metadata["Name"]+"=="+d.version '
    'for d in m.distributions())))'
)


def canonical(name):
    return re.sub(r"[-_.]+", "-", name).lower()


def inventory_entries(raw):
    result = {}
    for line in raw.splitlines():
        name, version = line.split("==", 1)
        name = canonical(name)
        if not name or not version or name in result:
            raise ValueError("invalid or duplicated inventory entry")
        result[name] = version
    if not result:
        raise ValueError("empty inventory")
    return result


def assess(inventory, report):
    expected = inventory_entries(inventory)
    observed = {}
    affected = 0
    for item in report["dependencies"]:
        name = canonical(item["name"])
        if name in observed or "skip_reason" in item:
            raise ValueError("incomplete advisory scan")
        observed[name] = item["version"]
        if not isinstance(item["vulns"], list):
            raise ValueError("invalid advisory list")
        affected += bool(item["vulns"])
    if observed != expected:
        raise ValueError("advisory inventory mismatch")
    return {"packages": len(expected), "affected": affected}


def check_direct_pins(environment, lock_text):
    source, extras = DIRECT_INPUTS[environment]
    lines = (ROOT / source).read_text(encoding="utf-8").splitlines() if source else []
    direct = [line.strip() for line in lines if line.strip() and not line.lstrip().startswith("#")]
    direct.extend(extras)
    locked = {line.split(" ", 1)[0] for line in lock_text.splitlines()
              if line and not line[0].isspace()}
    if not all(pin in locked for pin in direct):
        raise ValueError("direct pins do not match lock")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("environment", choices=PYTHON)
    parser.add_argument("--output-dir", required=True, type=Path)
    args = parser.parse_args()
    if sys.version_info[:2] != PYTHON[args.environment]:
        parser.error("incorrect Python minor for selected lock")
    lock = ROOT / "requirements" / "locks" / (args.environment + ".txt")
    check_direct_pins(args.environment, lock.read_text(encoding="utf-8"))
    output = args.output_dir.resolve()
    output.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix="fixturekit-locked-") as directory:
        env = Path(directory) / "env"
        clean_env = child_environment()
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(env)], env=clean_env, check=True, timeout=120)
        python = env / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
        subprocess.run(["uv", "pip", "sync", "--python", str(python),
                        "--require-hashes", "--only-binary", ":all:", str(lock)], env=clean_env, check=True, timeout=360)
        inventory = subprocess.check_output([str(python), "-c", INVENTORY], env=clean_env, text=True, timeout=30)
        inventory_entries(inventory)
        path = output / "inventory.txt"
        path.write_text(inventory, encoding="utf-8")
        report = output / "advisories.json"
        result = subprocess.run([sys.executable, "-m", "pip_audit", "--disable-pip",
                                 "--no-deps", "-r", str(path), "-f", "json", "-o", str(report),
                                 "--timeout", "15"], env=clean_env, timeout=360)
        if not report.is_file():
            raise RuntimeError("advisory scan did not produce a report")
        summary = assess(inventory, json.loads(report.read_text(encoding="utf-8")))
        summary["environment"] = args.environment
        print(json.dumps(summary, sort_keys=True))
        return 0 if result.returncode == 0 and summary["affected"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
