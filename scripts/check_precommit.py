"""Exercise the real hook in a disposable synthetic consumer repository."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd, env):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                          text=True, timeout=180, check=False)


def package_lock(lock_name, package):
    """Extract one exact, unconditional pin from an existing audited lock."""
    lines = (ROOT / f"requirements/locks/{lock_name}.txt").read_text(encoding="utf-8").splitlines()
    matches = [i for i, line in enumerate(lines) if line.startswith(package + "==")]
    if len(matches) != 1:
        raise ValueError("missing or ambiguous package lock")
    i = matches[0]
    first = re.fullmatch(re.escape(package) + r"==([0-9]+(?:\.[0-9]+)*) \\", lines[i])
    if not first:
        raise ValueError("invalid package lock")
    block = [lines[i]]
    hashes = set()
    while block[-1].endswith("\\"):
        i += 1
        if i >= len(lines):
            raise ValueError("incomplete package lock")
        line = lines[i]
        match = re.fullmatch(r"    --hash=sha256:([0-9a-f]{64})(?: \\)?", line)
        if not match:
            raise ValueError("invalid package hash")
        hashes.add(match[1])
        block.append(line)
    if not hashes:
        raise ValueError("missing package hashes")
    return first[1], hashes, "\n".join(block) + "\n"


def setuptools_lock():
    return package_lock("release-build", "setuptools")


def verify_seed_pip(embed):
    version, hashes, _ = package_lock("audit-tools", "pip")
    wheel = embed / f"pip-{version}-py3-none-any.whl"
    if wheel.is_symlink() or not wheel.is_file():
        raise ValueError("locked pip seed missing")
    if wheel.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("oversized pip seed")
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    if digest not in hashes:
        raise ValueError("pip seed hash mismatch")
    return version, digest


def virtualenv_seed_directory():
    import virtualenv
    return Path(virtualenv.__file__).parent / "seed/wheels/embed"


def verify_installed_pip(site, wheel, version):
    """Compare installed pip payload and immutable metadata with the verified seed."""
    metadata = f"pip-{version}.dist-info"
    expected = set()
    with zipfile.ZipFile(wheel) as archive:
        for member in archive.infolist():
            path = PurePosixPath(member.filename)
            if member.is_dir() or path.parts[0] not in ("pip", metadata):
                continue
            if path.parts[0] == metadata and path.name == "RECORD":
                continue
            if path.is_absolute() or ".." in path.parts or path in expected:
                raise ValueError("invalid pip wheel member")
            expected.add(path)
            installed = site.joinpath(*path.parts)
            if (not installed.is_file() or installed.is_symlink()
                    or any(parent.is_symlink() for parent in installed.parents
                           if parent != site and site in parent.parents)
                    or installed.stat().st_size != member.file_size
                    or installed.read_bytes() != archive.read(member)):
                raise ValueError("installed pip payload mismatch")
    if not expected or not any(path.parts[0] == "pip" for path in expected):
        raise ValueError("empty pip wheel payload")
    for path in (site / "pip").rglob("*"):
        relative = PurePosixPath(path.relative_to(site).as_posix())
        if path.is_symlink():
            raise ValueError("unexpected pip symlink")
        if path.is_file() and relative not in expected:
            if path.suffix != ".pyc" or path.parent.name != "__pycache__":
                raise ValueError("unexpected installed pip payload")
    return len(expected)


def verify_hook_pip(cache):
    candidates = sorted(cache.glob("repo*/py_env-*"))
    if len(candidates) != 1:
        raise ValueError("unexpected hook environment count")
    root = candidates[0]
    sites = [root / "Lib/site-packages"] if sys.platform == "win32" else list(root.glob("lib/python*/site-packages"))
    if len(sites) != 1 or not sites[0].is_dir():
        raise ValueError("unexpected hook site-packages")
    embed = virtualenv_seed_directory()
    version, _ = verify_seed_pip(embed)
    count = verify_installed_pip(sites[0], embed / f"pip-{version}-py3-none-any.whl", version)
    print("Installed pip payload matches seed:", count, "files")


def verify_wheelhouse(directory):
    version, hashes, _ = setuptools_lock()
    expected = directory / f"setuptools-{version}-py3-none-any.whl"
    if set(directory.iterdir()) != {expected} or expected.is_symlink() or not expected.is_file():
        raise ValueError("unexpected hook build wheelhouse")
    if expected.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("oversized hook build wheel")
    digest = hashlib.sha256(expected.read_bytes()).hexdigest()
    if digest not in hashes:
        raise ValueError("hook build wheel hash mismatch")
    return digest


def clean_pip_env(base):
    env = {key: value for key, value in base.items()
           if not key.upper().startswith(("PIP_", "VIRTUALENV_"))}
    env.update(PIP_CONFIG_FILE=os.devnull, PIP_DISABLE_PIP_VERSION_CHECK="1",
               PIP_NO_CACHE_DIR="1")
    return env


def prepare_wheelhouse(directory):
    """Download only the hash-verified backend wheel into a new directory."""
    _, _, lock = setuptools_lock()
    directory = directory.resolve()
    directory.mkdir()
    with tempfile.TemporaryDirectory(prefix="fixturekit-hook-lock-") as tmp:
        requirements = Path(tmp) / "backend.txt"
        requirements.write_text(lock, encoding="utf-8")
        result = run([sys.executable, "-m", "pip", "download",
                      "--index-url", "https://pypi.org/simple",
                      "--require-hashes", "--only-binary", ":all:", "--no-deps",
                      "-r", str(requirements), "--dest", str(directory)],
                     ROOT, clean_pip_env(os.environ))
        if result.returncode:
            raise ValueError("hook build wheel download failed")
    print("Verified hook build backend SHA256:", verify_wheelhouse(directory))


def locked_hook_env(base, directory, root):
    directory = directory.resolve()
    digest = verify_wheelhouse(directory)
    seed_version, seed_digest = verify_seed_pip(virtualenv_seed_directory())
    env = clean_pip_env(base)
    env.update(PIP_NO_INDEX="1", PIP_FIND_LINKS=directory.as_uri(),
               VIRTUALENV_NO_PERIODIC_UPDATE="1", VIRTUALENV_NO_DOWNLOAD="1",
               VIRTUALENV_PIP=seed_version, VIRTUALENV_NO_SETUPTOOLS="1",
               VIRTUALENV_CONFIG_FILE=os.devnull,
               VIRTUALENV_APP_DATA=str(root / "virtualenv-app-data"))
    print("Restricted hook build backend SHA256:", digest)
    print("Verified pinned virtualenv pip seed:", seed_version, seed_digest)
    return env


def hook_inventory(cache, cwd, env):
    """Inspect the one disposable hook environment before cache cleanup."""
    candidates = sorted(cache.glob("repo*/py_env-*"))
    if len(candidates) != 1:
        raise ValueError("unexpected hook environment count")
    python = candidates[0] / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    result = run([str(python), "-I", "-c",
                  'import importlib.metadata as m; print("\\n".join(sorted(d.metadata["Name"]+"=="+d.version for d in m.distributions())))'],
                 cwd, env)
    if result.returncode or not result.stdout or len(result.stdout) > 65536:
        raise ValueError("hook inventory failed")
    pins = {}
    for line in result.stdout.splitlines():
        name, sep, version = line.partition("==")
        if not sep or not name or not version or name.lower() in pins:
            raise ValueError("invalid hook inventory")
        pins[name.lower()] = version
    if "iot-fixturekit" not in pins:
        raise ValueError("hook package missing from inventory")
    return result.stdout


def check(inventory_path=None, build_wheelhouse=None):
    if inventory_path is not None and inventory_path.exists():
        raise FileExistsError("inventory already exists")
    rev = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                  text=True, timeout=10).strip()
    with tempfile.TemporaryDirectory(prefix="fixturekit-hook-") as tmp:
        root = Path(tmp)
        repo = root / "consumer"
        repo.mkdir()
        env = dict(os.environ, PRE_COMMIT_HOME=str(root / "cache"))
        if build_wheelhouse is not None:
            env = locked_hook_env(env, build_wheelhouse, root)
        if run(["git", "init", "-q"], repo, env).returncode:
            raise ValueError("consumer setup failed")
        (repo / "fixtures").mkdir()
        (repo / "unrelated").mkdir()
        cases = (
            ("fixtures/clean.json", '{"temperature":21.2}', 0, "Passed"),
            ("fixtures/finding.json", '{"password":"SYNTHETIC_MARKER"}', 1, "sensitive-field"),
            ("fixtures/invalid.json", '{"value":1,"value":2}', 1, "unreadable-or-invalid"),
            ("fixtures/upper.JSON", '{"password":"SYNTHETIC_MARKER"}', 1, "sensitive-field"),
            ("fixtures/mixed.JsOn", '{"temperature":21.2}', 0, "Passed"),
            ("fixtures/clean.HAR", '{"log":{"entries":[{"request":{"headers":[{"name":"Authorization","value":""}]}}]}}', 0, "Passed"),
            ("fixtures/finding.HAR", '{"log":{"entries":[{"response":{"cookies":[{"name":"demo","value":"SYNTHETIC_MARKER"}]}}]}}', 1, "har-unmasked-cookie"),
            ("fixtures/invalid.har", '{"log":{"entries":[{"request":null}]}}', 1, "unreadable-or-invalid"),
            ("unrelated/ignored.json", '{"password":"SYNTHETIC_OUTSIDE_SCOPE"}', 0, "Skipped"),
            ("unrelated/ignored.JSON", '{"password":"SYNTHETIC_OUTSIDE_SCOPE"}', 0, "Skipped"),
        )
        for path, content, _, _ in cases:
            (repo / path).write_text(content + "\n", encoding="utf-8")
        (repo / ".pre-commit-config.yaml").write_text(json.dumps({
            "repos": [{"repo": str(ROOT), "rev": rev,
                       "hooks": [{"id": "iot-fixture-audit"}]}],
        }), encoding="utf-8")
        if run(["git", "add", "."], repo, env).returncode:
            raise ValueError("consumer staging failed")
        for path, _, expected_code, marker in cases:
            result = run([sys.executable, "-m", "pre_commit", "run", "--files", path], repo, env)
            output = result.stdout + result.stderr
            if (result.returncode != expected_code or marker not in output
                    or "SYNTHETIC_MARKER" in output or "SYNTHETIC_OUTSIDE_SCOPE" in output):
                raise ValueError("hook contract mismatch")
        if inventory_path is not None or build_wheelhouse is not None:
            inventory = hook_inventory(root / "cache", repo, env)
            if build_wheelhouse is not None:
                pins = dict(line.split("==", 1) for line in inventory.splitlines())
                if pins.get("pip") != env["VIRTUALENV_PIP"] or set(pins) != {"pip", "iot-fixturekit"}:
                    raise ValueError("unexpected locked hook inventory")
                verify_hook_pip(root / "cache")
            if inventory_path is not None:
                with inventory_path.open("x", encoding="utf-8") as handle:
                    handle.write(inventory)
    print(f"Pre-commit consumer contracts PASS ({len(cases)}/{len(cases)})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare-wheelhouse", type=Path)
    mode.add_argument("--build-wheelhouse", type=Path)
    args = parser.parse_args()
    if args.prepare_wheelhouse is not None and args.inventory is not None:
        parser.error("--inventory requires a hook check")
    try:
        if args.prepare_wheelhouse is not None:
            prepare_wheelhouse(args.prepare_wheelhouse)
        else:
            check(args.inventory, args.build_wheelhouse)
    except (OSError, ValueError, zipfile.BadZipFile, subprocess.SubprocessError):
        print("Pre-commit consumer check failed.", file=sys.stderr)
        raise SystemExit(2)
