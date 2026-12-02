"""Measure fixed synthetic Core workloads in separate subprocesses.

No external inputs, optional dependencies, network or device connections.
POSIX resource measurements are descriptive, not CI performance thresholds.
"""
import argparse
import json
import platform
import statistics
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SIZES = (100, 1000, 10000)
CASES = ("project", "audit", "audit-text")


def measure(case, size):
    import resource
    sys.path.insert(0, str(ROOT / "src"))
    from iot_fixturekit import build_fixture
    from iot_fixturekit.audit import audit_file, audit_text
    from iot_fixturekit.cli import read_json, serialize_fixture
    from tempfile import TemporaryDirectory

    row = {"enabled": True, "power": 12.5, "state": "idle",
           "unused": "synthetic measurement"}
    policy = {"type": "array", "max_items": 10000, "items": {
        "type": "object", "fields": {
            "enabled": {"type": "boolean"},
            "power": {"type": "number", "min": 0, "max": 100},
            "state": {"type": "enum", "values": ["idle"]},
        }}}
    with TemporaryDirectory(prefix="fixturekit-measure-") as directory:
        path = Path(directory) / "input.json"
        if case == "audit-text":
            raw = ("ordinary synthetic log entry\n" * size).encode()
        else:
            raw = json.dumps([row] * size, separators=(",", ":")).encode()
        path.write_bytes(raw)
        del raw
        input_bytes = path.stat().st_size
        start = time.perf_counter()
        cpu = time.process_time()
        if case == "project":
            output = serialize_fixture(build_fixture(read_json(path), policy, profile="demo"))
            if len(json.loads(output)["data"]) != size:
                raise ValueError("unexpected projection")
            result_count = size
        elif case == "audit":
            findings = audit_file(path)
            if findings:
                raise ValueError("unexpected findings")
            result_count = len(findings)
        else:
            findings = audit_text(path.read_text(encoding="utf-8"))
            if findings:
                raise ValueError("unexpected findings")
            result_count = len(findings)
        wall = time.perf_counter() - start
        cpu = time.process_time() - cpu
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # macOS reports bytes; Linux reports KiB.
        peak_bytes = peak if sys.platform == "darwin" else peak * 1024
    return {"case": case, "size": size, "input_bytes": input_bytes,
            "result_count": result_count, "wall_ms": round(wall * 1000, 3),
            "cpu_ms": round(cpu * 1000, 3), "peak_rss_bytes": peak_bytes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--size", type=int, choices=SIZES)
    args = parser.parse_args(argv)
    if sys.platform not in ("darwin", "linux"):
        parser.error("resource measurements supported on macOS and Linux")
    if bool(args.case) != bool(args.size):
        parser.error("--case and --size must be supplied together")
    if args.case:
        print(json.dumps(measure(args.case, args.size)))
        return 0
    rows = []
    for case in CASES:
        for size in SIZES:
            samples = []
            for _ in range(3):
                child = subprocess.run([sys.executable, str(Path(__file__).resolve()),
                                        "--case", case, "--size", str(size)],
                                       capture_output=True, text=True, timeout=30, check=True)
                samples.append(json.loads(child.stdout))
            row = {"case": case, "size": size,
                   "input_bytes": samples[0]["input_bytes"], "samples": samples}
            for name in ("wall_ms", "cpu_ms", "peak_rss_bytes"):
                row["median_" + name] = statistics.median(s[name] for s in samples)
            rows.append(row)
    print(json.dumps({"schema_version": 1, "python": platform.python_version(),
                      "platform": platform.system(), "architecture": platform.machine(),
                      "results": rows}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
