"""Rehearse the recorded switch consumer outside the source checkout."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from child_environment import child_environment
from check_tool_lock_inputs import check_file

ROOT = Path(__file__).resolve().parents[1]
WHEEL_PIN = ("iot-fixturekit==0.1.0a8 "
             "--hash=sha256:34c47a53d4d35b8614db7ab9f4af8c180c9fc3f9f588f2e9c3c30e6f2b2293ab")
TRACE_HASH = "0469ef5118c31f76fb7e6be980df5a7b6c6b442ae9834abb8fd8e662a79be822"


def run(output):
    import hashlib
    if sys.version_info[:2] != (3, 12):
        raise ValueError("Python 3.12 required")
    check_file("release-test")
    output = Path(output).resolve()
    output.mkdir(exist_ok=False)
    env = {k: v for k, v in child_environment().items()
           if not k.upper().startswith("PYTEST_")}
    env["PYTEST_DISABLE_PLUGIN_AUTOLOAD"] = "1"
    sample = ROOT / "examples/tplink-replay"
    trace = (sample / "switch-trace.json").read_bytes()
    if hashlib.sha256(trace).hexdigest() != TRACE_HASH:
        raise ValueError("recorded trace hash mismatch")
    # Keep the relative layout used by the example, but not the package source.
    example = output / "examples/tplink-replay"
    example.mkdir(parents=True)
    (example / "switch-trace.json").write_bytes(trace)
    shutil.copyfile(sample / "test_switch_replay.py", example / "test_switch_replay.py")
    (output / "scripts").mkdir()
    shutil.copyfile(ROOT / "scripts/tplink_trace.py", output / "scripts/tplink_trace.py")
    shutil.copyfile(ROOT / "requirements/locks/release-test.txt", output / "test-tools.txt")
    (output / "published.txt").write_text(WHEEL_PIN + "\n", encoding="ascii")
    venv = output / "env"
    python = venv / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")

    def command(args, timeout):
        subprocess.run([str(x) for x in args], cwd=output, env=env,
                       check=True, timeout=timeout)

    command([sys.executable, "-m", "venv", "--without-pip", venv], 120)
    command([sys.executable, "-m", "pip", "--python", python,
             "install", "--require-hashes", "--only-binary", ":all:",
             "-r", "test-tools.txt", "-r", "published.txt"], 360)
    command([python, "-c",
             "from importlib.metadata import version; "
             "from importlib.util import find_spec; "
             "from pathlib import Path; import iot_fixturekit; "
             "assert version('iot-fixturekit') == '0.1.0a8'; "
             "assert find_spec('homeassistant') is None; "
             "assert Path(iot_fixturekit.__file__).resolve().is_relative_to(Path('env').resolve())"], 30)
    command([python, "-m", "pytest", "-p", "iot_fixturekit.pytest_plugin",
             "-q", "examples/tplink-replay/test_switch_replay.py"], 60)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        run(args.output_dir)
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(2, "Published switch consumer check failed.\n")


if __name__ == "__main__":
    main()
