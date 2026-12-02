"""Install and audit the fixed CI audit-tool environment in a new directory."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit

from audit_dependency_lock import INVENTORY, assess
from child_environment import child_environment
from check_tool_lock_inputs import check_file

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "requirements/locks/audit-tools.txt"


def bootstrap_pip(output):
    """Fetch a locked universal pip wheel using only the host standard library."""
    lock = LOCK.read_text(encoding="utf-8")
    match = re.search(r"(?m)^pip==([0-9]+(?:[.][0-9]+)*) \\\n((?:    --hash=sha256:[0-9a-f]{64}(?: \\)?\n)+)", lock)
    if not match or len(re.findall(r"(?m)^pip==", lock)) != 1:
        raise ValueError("missing or ambiguous bootstrap pip lock")
    version = match[1]
    hashes = set(re.findall(r"sha256:([0-9a-f]{64})", match[2]))
    name = f"pip-{version}-py3-none-any.whl"
    metadata = fetch_bytes(f"https://pypi.org/pypi/pip/{version}/json",
                           "pypi.org", 2 * 1024 * 1024)
    matches = [item for item in json.loads(metadata)["urls"]
               if item.get("filename") == name and item.get("packagetype") == "bdist_wheel"]
    if len(matches) != 1 or matches[0]["digests"]["sha256"] not in hashes:
        raise ValueError("bootstrap pip metadata not in lock")
    item = matches[0]
    data = fetch_bytes(item["url"], "files.pythonhosted.org", 16 * 1024 * 1024)
    digest = hashlib.sha256(data).hexdigest()
    if digest != item["digests"]["sha256"] or digest not in hashes or len(data) != item["size"]:
        raise ValueError("bootstrap pip wheel mismatch")
    wheel = output / name
    with wheel.open("xb") as handle:
        handle.write(data)
    print("Verified bootstrap pip SHA256:", digest, flush=True)
    return wheel


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("unexpected bootstrap redirect")


def fetch_bytes(url, host, limit):
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or parsed.netloc != host or parsed.query
            or parsed.fragment or not parsed.path.startswith("/")):
        raise ValueError("unexpected bootstrap URL")
    with urllib.request.build_opener(NoRedirect()).open(url, timeout=30) as response:
        data = response.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("invalid bootstrap response size")
    return data


def bootstrap_install_command(python, wheel):
    # Start in the target interpreter directly: pip --python re-executes
    # its internal runner, triggering Windows pip self-modification protection.
    return [str(python), "-I", "-c",
            "import runpy,sys; sys.path.insert(0,sys.argv.pop(1)); runpy.run_module('pip',run_name='__main__')",
            str(wheel), "install", "--index-url", "https://pypi.org/simple",
            "--require-hashes", "--only-binary", ":all:", "-r", str(LOCK)]


def install(output):
    if sys.version_info[:2] not in ((3, 12), (3, 13), (3, 14)):
        raise ValueError("Python 3.12, 3.13 or 3.14 required")
    check_file("audit-tools")
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    env = child_environment()
    env.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1")
    wheel = bootstrap_pip(output)
    venv = output / "env"
    subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)],
                   env=env, check=True, timeout=120)
    bindir = venv / ("Scripts" if sys.platform == "win32" else "bin")
    python = bindir / ("python.exe" if sys.platform == "win32" else "python")
    subprocess.run(bootstrap_install_command(python, wheel), env=env,
                   check=True, timeout=360)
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
