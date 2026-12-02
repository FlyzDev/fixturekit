"""Install and audit the fixed CI audit-tool environment in a new directory."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

from audit_dependency_lock import INVENTORY, assess
from child_environment import child_environment
from check_tool_lock_inputs import check_file

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements/locks/audit-tools.txt"


def install(output):
    if sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)):
        raise ValueError("Python 3.12, 3.13 or 3.14 required")
    check_file("audit-tools")
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    env = child_environment()
    venv = output / "env"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)],
                   env=env, check=True, timeout=120)
    bindir = venv / ("Scripts" if sys.platform == "win32" else "bin")
    python = bindir / ("python.exe" if sys.platform == "win32" else "python")
    subprocess.run([sys.executable, "-m", "pip", "--python", str(python),
                    "install", "--require-hashes", "--only-binary", ":all:",
                    "-r", str(LOCK)], env=env, check=True, timeout=360)
    inventory = subprocess.check_output([str(python), "-c", INVENTORY],
                                        env=env, text=True, timeout=30)
    path = output / "inventory.txt"
    path.write_text(inventory, encoding="utf-8")
    report = output / "advisories.json"
    scan = subprocess.run([str(python), "-m", "pip_audit", "--disable-pip",
                           "--no-deps", "-r", str(path), "-f", "json",
                           "-o", str(report), "--timeout", "15"],
                          env=env, timeout=360)
    result = assess(inventory, json.loads(report.read_text(encoding="utf-8")))
    print(json.dumps(result, sort_keys=True))
    if scan.returncode or result["affected"]:
        raise ValueError("audit tool inventory did not pass")
    return bindir


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--github-path", action="store_true")
    args = parser.parse_args()
    if args.github_path and not os.environ.get("GITHUB_PATH"):
        parser.error("--github-path requires GITHUB_PATH")
    try:
        bindir = install(args.output_dir)
        if args.github_path:
            with open(os.environ["GITHUB_PATH"], "a", encoding="utf-8") as handle:
                handle.write(str(bindir) + "\n")
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(2, type(exc).__name__ + ": audit tool setup failed\n")


if __name__ == "__main__":
    main()
