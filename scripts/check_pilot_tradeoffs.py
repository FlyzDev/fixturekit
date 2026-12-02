"""Compare current published Alpha 9 with narrow maintainer-local alternatives."""
import argparse
import ast
from copy import deepcopy
import hashlib
import json
import os
from pathlib import Path
import tempfile

from iot_fixturekit.audit import audit_json
from iot_fixturekit.tuya import convert_diagnostics, AuditRejected

SOURCE_SHA = "e4cd8d7c2bb61c907252b869439368abfc98ff307ca490b1010e3383d9621ee7"
MEDIA = ("alarm_message", "alarm_msg", "doorbell_pic", "movement_detect_pic")


def local_overkiz(node):
    if isinstance(node, dict):
        return (node.get("name") == "core:SerialNumber" and
                node.get("value") != "*") or any(local_overkiz(v) for v in node.values())
    return isinstance(node, list) and any(local_overkiz(v) for v in node)


def local_ssl(node):
    if isinstance(node, dict):
        return ("ssl" in node and node["ssl"] not in (None, "", "<redacted>")) or any(
            local_ssl(v) for v in node.values())
    return isinstance(node, list) and any(local_ssl(v) for v in node)


def compare_small_checks():
    for value in ("*", "SYNTHETIC_ONLY"):
        for nesting in (0, 1, 2):
            node = {"name": "core:SerialNumber", "value": value}
            for _ in range(nesting):
                node = [node]
            assert local_overkiz(node) == bool(audit_json(node, "overkiz"))
    for value in (None, "", "<redacted>", {"marker": "SYNTHETIC_ONLY"}):
        for nesting in (0, 1, 2):
            node = {"ssl": value}
            for _ in range(nesting):
                node = [node]
            assert local_ssl(node) == bool(audit_json(node, "pyisyox"))
    print("Local alternatives match selected Overkiz 6/6 and PyISYox 12/12 cases")


def upstream_validator(path):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != SOURCE_SHA:
        raise ValueError("unexpected upstream test revision")
    tree = ast.parse(data)
    body = []
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name):
            if node.targets[0].id in {"_EXCLUDE_KEYS", "_REDACTED_DPCODES"}:
                body.append(node)
        elif isinstance(node, ast.FunctionDef) and node.name == "test_fixtures_valid":
            node.decorator_list = []
            body.append(node)
    assert len(body) == 3
    namespace = {"json": json, "Any": object}
    exec(compile(ast.Module(body=body, type_ignores=[]), "reviewed_upstream_test", "exec"), namespace)
    return namespace["test_fixtures_valid"]


def manual(doc):
    # Equivalent to the README extraction, kept in memory for comparison.
    data = deepcopy(doc["data"])
    for key in ("id", "terminal_id", "home_assistant"):
        data.pop(key, None)
    return f'{data["category"]}_{data["product_id"]}.json', data


def compare_tuya(path):
    validate = upstream_validator(path)
    baseline = {"category": "cz", "product_id": "DemoPlug01", "status": {"switch_1": True}}
    rows = [("clean", {}, True, True, True),
            ("device-info", {"device_info": "SYNTHETIC_ONLY"}, True, False, True),
            ("password-marker", {"password": "SYNTHETIC_ONLY"}, True, False, False)]
    rows.extend((key, {key: "SYNTHETIC_ONLY"}, False, True, True) for key in MEDIA)
    rows.extend(("redacted-" + key, {key: "**REDACTED**"}, True, True, True) for key in MEDIA)
    with tempfile.TemporaryDirectory() as tmp:
        old = Path.cwd()
        try:
            os.chdir(tmp)
            folder = Path("tests/fixtures/devices")
            folder.mkdir(parents=True)
            for label, status, upstream_pass, audit_pass, conversion_pass in rows:
                doc = {"data": deepcopy(baseline)}
                doc["data"]["id"] = "SYNTHETIC_ID"
                doc["data"]["status"].update(status)
                name, candidate = manual(doc)
                target = folder / name
                target.write_text(json.dumps(candidate), encoding="utf-8")
                try:
                    validate(target.stem)
                    accepted = True
                except AssertionError:
                    accepted = False
                assert accepted == upstream_pass, label
                assert (not audit_json(candidate, "tuya")) == audit_pass, label
                try:
                    _, converted = convert_diagnostics(doc)
                    converted_ok = True
                    assert converted["status"]["switch_1"] is True
                except AuditRejected:
                    converted_ok = False
                assert converted_ok == conversion_pass, label
                print(label, "upstream", accepted, "audit", audit_pass, "convert", converted_ok)
        finally:
            os.chdir(old)
    print("Tuya comparative cases:", len(rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream_test", type=Path)
    args = parser.parse_args()
    compare_small_checks()
    compare_tuya(args.upstream_test.resolve())


if __name__ == "__main__":
    main()

