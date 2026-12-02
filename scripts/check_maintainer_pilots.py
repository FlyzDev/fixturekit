"""First-party synthetic maintainer experiments using reviewed upstream source snapshots."""
import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import tempfile
from unittest.mock import patch

from iot_fixturekit.audit import audit_json
from iot_fixturekit.tuya import convert_diagnostics

PINS = {
    "overkiz.py": "2bc24c118456d8c0113817fc9cadf44e00cbfb1c8664b74589a5515fe8c6a47a",
    "pyisyox.py": "1525a9ad4150c6f7cb512c23d1ee0c2e6d0095244b83026dfa32937fae046c3b",
    "pyisyox-tests.py": "a8c72647785445273e78c45404328c275b774cd1c5a9b61632aec20d257a130e",
    "tuya-loader.py": "d55ee9d801ee63e30f6c683d9661f63821b4c0ecc2b6e3426c3b87250f8a8af8",
}


def source(root, name):
    path = root / name
    assert hashlib.sha256(path.read_bytes()).hexdigest() == PINS[name]
    return path


def load(root, name):
    path = source(root, name)
    spec = importlib.util.spec_from_file_location("pilot_" + name.replace("-", "_").split(".")[0], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def rules(data, profile):
    return {x.rule for x in audit_json(data, profile)}


def overkiz(root):
    mod = load(root, "overkiz.py")
    state = {"name": "core:SerialNumber", "value": "SYNTHETIC_ONLY"}
    normal = {"states": [state], "position": 21}
    nested = {"states": [[state]], "position": 21}
    original = deepcopy(nested)
    clean = mod.obfuscate_sensitive_data(normal)
    missed = mod.obfuscate_sensitive_data(nested)
    assert rules(clean, "overkiz") == set()
    assert missed == nested == original
    assert rules(missed, "generic") == set()
    assert rules(missed, "overkiz") == {"overkiz-unmasked-state"}
    assert clean["position"] == missed["position"] == 21
    print("Overkiz: ordinary masking accepted; synthetic nested-array state flagged")


def pyisyox(root):
    mod = load(root, "pyisyox.py")
    data = {"data": {"ssl": {"marker": "SYNTHETIC_ONLY"}, "state": 21}}
    original = deepcopy(data)
    clean = mod.redact_sensitive(data)
    # Inspect only the three regex declarations, never upstream fixture data.
    tree = ast.parse(source(root, "pyisyox-tests.py").read_text())
    patterns = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in {"JWT_RE", "MAC_RE", "EMAIL_RE"}:
                patterns[name] = re.compile(ast.literal_eval(node.value.args[0]))
    assert len(patterns) == 3
    assert not any(p.search(json.dumps(data)) for p in patterns.values())
    assert rules(data, "generic") == set()
    assert rules(data, "pyisyox") == {"pyisyox-unmasked-ssl"}
    assert rules(clean, "pyisyox") == set()
    assert clean["data"]["state"] == 21 and data == original
    print("PyISYox: SSL container check complements three existing lexical rules")


def tuya(root):
    mod = load(root, "tuya-loader.py")
    raw = {"data": {
        "id": "SYNTHETIC_ID", "category": "cz", "product_id": "DemoPlug01",
        "name": "Synthetic plug", "product_name": "Synthetic plug model",
        "online": True, "support_local": True, "local_strategy": None,
        "function": {"switch_1": {"type": "Boolean", "value": "{}"},
                     "synthetic_json": {"type": "Json", "value": "{}"}},
        "status_range": {"switch_1": {"type": "Boolean", "value": "{}"}},
        "status": {"switch_1": True, "synthetic_json": {"level": 21}},
    }}
    original = deepcopy(raw)
    name, candidate = convert_diagnostics(raw)
    assert raw == original and "id" not in candidate
    assert candidate["local_strategy"] is None
    assert rules(candidate, "tuya") == set()
    with tempfile.TemporaryDirectory() as tmp:
        before = Path.cwd()
        try:
            os.chdir(tmp)
            target = Path("tests/fixtures/devices")
            target.mkdir(parents=True)
            (target / name).write_text(json.dumps(candidate), encoding="utf-8")
            device = mod.create_device(name)
            assert device.local_strategy == {}
            assert device.status["switch_1"] is True
            assert json.loads(device.status["synthetic_json"]) == {"level": 21}
        finally:
            os.chdir(before)
    print("Tuya: current loader accepts preserved null local strategy and JSON datapoint")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("reviewed_sources", type=Path)
    args = p.parse_args()
    root = args.reviewed_sources.resolve()
    with patch("socket.socket.connect", side_effect=AssertionError("network prohibited")), \
         patch("socket.getaddrinfo", side_effect=AssertionError("DNS prohibited")):
        overkiz(root)
        pyisyox(root)
        tuya(root)


if __name__ == "__main__":
    main()

