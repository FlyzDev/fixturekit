import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time
import zipfile

parser = argparse.ArgumentParser(description="Measure the exact published Tuya starter in a new local directory")
parser.add_argument("archive", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
archive = args.archive.resolve()
root = args.output.resolve()
root.mkdir(exist_ok=False)
if hashlib.sha256(archive.read_bytes()).hexdigest() != "982e40f2203e492c4414cf55d66db450afdc2670d8f523f2e532ab5cb4e85666":
    raise ValueError("starter digest mismatch")
workspace = root / "workspace"
workspace.mkdir()
with zipfile.ZipFile(archive) as z:
    z.extractall(workspace)
def timed(args, cwd, expect=0):
    start = time.perf_counter()
    p = subprocess.run(args, cwd=cwd, capture_output=True, text=True)
    elapsed = time.perf_counter() - start
    assert p.returncode == expect, (p.returncode, p.stderr)
    return elapsed
setup_venv = timed([sys.executable, "-m", "venv", ".venv"], workspace)
py = str(workspace / (".venv/Scripts/python.exe" if sys.platform == "win32" else ".venv/bin/python"))
setup_install = timed([py, "-m", "pip", "--isolated", "install", "--no-cache-dir", "--index-url", "https://pypi.org/simple", "--require-hashes", "--only-binary=:all:", "--no-deps", "-r", "requirements.txt"], workspace)
manual = '''import json
from pathlib import Path
import sys
d = json.load(open(sys.argv[1], encoding="utf-8"))["data"]
for k in ("id", "terminal_id", "home_assistant"):
    d.pop(k, None)
name = Path(sys.argv[2]) / f"{d['category']}_{d['product_id']}.json"
with name.open("w", encoding="utf-8") as f:
    json.dump(d, f, indent=2, ensure_ascii=False)
    f.write("\\n")
'''
# Baseline is the README extraction with caller-selected local review directory.
(workspace / "manual.py").write_text(manual)
data = json.loads((workspace / "diagnostic.json").read_text())
data["data"]["status"].pop("device_info", None)
(workspace / "clean.json").write_text(json.dumps(data))
samples = {"manual": [], "helper": []}
for i in range(30):
    for mode in (("manual", "helper") if i % 2 == 0 else ("helper", "manual")):
        out = workspace / f"{mode}-{i}"
        out.mkdir()
        args = [py, "-I", "manual.py", "clean.json", str(out)] if mode == "manual" else [py, "-I", "prepare_tuya.py", "clean.json", "--output-dir", str(out)]
        samples[mode].append(timed(args, workspace) * 1000)
        result = json.loads((out / "cz_DemoPlug01.json").read_text())
        assert result == {k:v for k,v in data["data"].items() if k not in ("id","terminal_id","home_assistant")}
for label, inp in (("device-info", "diagnostic.json"), ("media", "diagnostic-rejected.json")):
    for mode in ("manual", "helper"):
        out = workspace / f"{mode}-{label}"
        out.mkdir()
        args = [py, "-I", "manual.py", inp, str(out)] if mode == "manual" else [py, "-I", "prepare_tuya.py", inp, "--output-dir", str(out)]
        timed(args, workspace, 1 if mode == "helper" and label == "media" else 0)
        if mode == "helper" and label == "media":
            assert not list(out.iterdir())
        elif label == "device-info":
            content = json.loads((out / "cz_DemoPlug01.json").read_text())
            assert content["status"]["device_info"] == ("" if mode == "helper" else "DEMO_ENCODED_INFO")
result = {"python": sys.version.split()[0], "trials_per_mode": 30, "venv_seconds": round(setup_venv,3), "install_seconds": round(setup_install,3), "conversion_ms": {k: {"median":round(statistics.median(v),3),"min":round(min(v),3),"max":round(max(v),3)} for k,v in samples.items()}, "clean_outputs_equal":30,"device_info_normalization":True,"media_reject_before_write":True}
(root / "result.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps(result,indent=2))
