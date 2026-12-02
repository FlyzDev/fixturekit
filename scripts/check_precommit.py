"""Exercise the real hook in a disposable synthetic consumer repository."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def run(args, cwd, env):
    return subprocess.run(args, cwd=cwd, env=env, capture_output=True,
                          text=True, timeout=180, check=False)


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


def check(inventory_path=None):
    if inventory_path is not None and inventory_path.exists():
        raise FileExistsError("inventory already exists")
    rev = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                  text=True, timeout=10).strip()
    with tempfile.TemporaryDirectory(prefix="fixturekit-hook-") as tmp:
        root = Path(tmp)
        repo = root / "consumer"
        repo.mkdir()
        env = dict(os.environ, PRE_COMMIT_HOME=str(root / "cache"))
        if run(["git", "init", "-q"], repo, env).returncode:
            raise ValueError("consumer setup failed")
        (repo / "fixtures").mkdir()
        (repo / "unrelated").mkdir()
        cases = (
            ("fixtures/clean.json", '{"temperature":21.2}', 0, "Passed"),
            ("fixtures/finding.json", '{"password":"SYNTHETIC_MARKER"}', 1, "sensitive-field"),
            ("fixtures/invalid.json", '{"value":1,"value":2}', 1, "unreadable-or-invalid"),
            ("unrelated/ignored.json", '{"password":"SYNTHETIC_OUTSIDE_SCOPE"}', 0, "Skipped"),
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
        if inventory_path is not None:
            inventory = hook_inventory(root / "cache", repo, env)
            with inventory_path.open("x", encoding="utf-8") as handle:
                handle.write(inventory)
    print("Pre-commit consumer contracts PASS (4/4)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    try:
        check(args.inventory)
    except (OSError, ValueError, subprocess.SubprocessError):
        print("Pre-commit consumer check failed.", file=sys.stderr)
        raise SystemExit(2)
