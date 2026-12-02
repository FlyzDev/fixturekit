"""Executed against the installed package, not PYTHONPATH."""
import pytest


def test_auto_loaded_fixture(iot_fixture_check, tmp_path):
    candidate = tmp_path / "device.json"
    candidate.write_text('{"category":"cz","product_id":"demo","status":{}}')
    iot_fixture_check(candidate, profile="tuya")


def test_rejection_has_no_secret(iot_fixture_check, tmp_path):
    candidate = tmp_path / "device.json"
    candidate.write_text('{"password":"SYNTHETIC_SECRET_VALUE"}')
    with pytest.raises(pytest.fail.Exception) as error:
        iot_fixture_check(candidate)
    assert "sensitive-field" in str(error.value)
    assert "SYNTHETIC_SECRET_VALUE" not in str(error.value)


def test_invalid_input_is_rejected(iot_fixture_check, tmp_path):
    with pytest.raises(pytest.fail.Exception, match="unreadable or invalid"):
        iot_fixture_check(tmp_path / "missing.json")


def test_text_format(iot_fixture_check, tmp_path):
    candidate = tmp_path / "device.xml"
    candidate.write_text("<email>demo@example.invalid</email>")
    iot_fixture_check(candidate)


def test_tuya_profile_rejection(iot_fixture_check, tmp_path):
    candidate = tmp_path / "device.json"
    candidate.write_text('{"category":"cz","product_id":"demo","id":"DEMO"}')
    with pytest.raises(pytest.fail.Exception, match="tuya-forbidden-root"):
        iot_fixture_check(candidate, profile="tuya")


def test_explicit_placeholder_policy(iot_fixture_check, tmp_path):
    import json
    candidate = tmp_path / "device.json"
    config = tmp_path / "policy.json"
    value = "02:00:00:00:00:01"
    candidate.write_text(json.dumps({"wifi": {"mac": value}}))
    config.write_text(json.dumps({"version": 1, "placeholders": [
        {"path": ["wifi", "mac"], "rule": "mac", "value": value}]}))
    iot_fixture_check(candidate, policy_path=config)
    with pytest.raises(pytest.fail.Exception, match="mac"):
        iot_fixture_check(candidate)


def test_overkiz_profile(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text('{"states":[{"name":"core:SerialNumber","value":"*"}]}')
    iot_fixture_check(path, profile="overkiz")
    path.write_text('{"states":[{"name":"core:SerialNumber","value":"SYNTHETIC_SERIAL"}]}')
    with pytest.raises(pytest.fail.Exception, match="overkiz-unmasked-state") as err:
        iot_fixture_check(path, profile="overkiz")
    assert "SYNTHETIC_SERIAL" not in str(err.value)


def test_kasa_profile(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text('{"get_device_info":{"setup_code":"000-00-000"}}')
    iot_fixture_check(path, profile="kasa")
    path.write_text('{"get_device_info":{"setup_code":"SYNTHETIC"}}')
    with pytest.raises(pytest.fail.Exception, match="kasa-unmasked-pairing") as err:
        iot_fixture_check(path, profile="kasa")
    assert "SYNTHETIC" not in str(err.value)


def test_pyisyox_profile(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text('{"data":{"ssl":"<redacted>"}}')
    iot_fixture_check(path, profile="pyisyox")
    path.write_text('{"data":{"ssl":{"sample":"SYNTHETIC"}}}')
    with pytest.raises(pytest.fail.Exception, match="pyisyox-unmasked-ssl") as err:
        iot_fixture_check(path, profile="pyisyox")
    assert "SYNTHETIC" not in str(err.value)


def test_plugwise_profile(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.xml"
    path.write_text("<root><short_id>abcdefgh</short_id></root>")
    iot_fixture_check(path, profile="plugwise")
    path.write_text("<root><short_id>SYNTHETIC</short_id></root>")
    with pytest.raises(pytest.fail.Exception, match="plugwise-unmasked-field") as err:
        iot_fixture_check(path, profile="plugwise")
    assert "SYNTHETIC" not in str(err.value)


def test_vendor_auth_token(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text('{"authToken":"SYNTHETIC_NOT_A_CREDENTIAL"}')
    with pytest.raises(pytest.fail.Exception, match="sensitive-field") as err:
        iot_fixture_check(path)
    assert "SYNTHETIC_NOT_A_CREDENTIAL" not in str(err.value)
    path.write_text('{"authToken":"<redacted>"}')
    iot_fixture_check(path)


def test_optional_projection_fixture(iot_fixture_check, tmp_path):
    import json
    from iot_fixturekit import build_fixture
    path = tmp_path / "fixture.json"
    policy = {"type": "object", "fields": {"ok": {"type": "boolean"}},
              "optional_fields": {"value": {"type": "integer", "min": 0, "max": 10}}}
    fixture = build_fixture({"ok": True, "value": 2, "private": "SYNTHETIC"},
                            policy, profile="events")
    path.write_text(json.dumps(fixture))
    iot_fixture_check(path)
    assert fixture["data"] == {"ok": True, "value": 2}


def test_embedded_uri_credentials(iot_fixture_check, tmp_path):
    path = tmp_path / "fixture.json"
    path.write_text('{"streams":{"demo":["tapo://admin:SYNTHETIC_ONLY@192.0.2.10/"]}}')
    with pytest.raises(pytest.fail.Exception, match="uri-credentials") as err:
        iot_fixture_check(path)
    assert "SYNTHETIC_ONLY" not in str(err.value)
    assert "192.0.2.10" not in str(err.value)
    path.write_text('{"streams":{"demo":["tapo://192.0.2.10/"]}}')
    iot_fixture_check(path)


def test_oversized_input_rejected_without_filename(iot_fixture_check, tmp_path):
    path = tmp_path / "synthetic-private-name.json"
    with path.open("wb") as handle:
        handle.truncate(8 * 1024 * 1024 + 1)
    with pytest.raises(pytest.fail.Exception, match="unreadable or invalid") as err:
        iot_fixture_check(path)
    assert str(path) not in str(err.value)


def test_special_file_rejected_by_installed_plugin(tmp_path):
    import os
    import subprocess
    import sys

    if not hasattr(os, "mkfifo"):
        pytest.skip("POSIX FIFO")
    # Bound the real subprocess so a regression cannot hang CI.
    code = """
import os
from pathlib import Path
import pytest
from iot_fixturekit.pytest_plugin import check_fixture
root = Path.cwd()
for suffix, profile in ((".json", "generic"), (".txt", "generic"), (".xml", "plugwise")):
    path = root / ("synthetic-private-name" + suffix)
    os.mkfifo(path)
    with pytest.raises(pytest.fail.Exception, match="^fixture audit: unreadable or invalid input$"):
        check_fixture(path, profile=profile)
fixture = root / "regular.json"
fixture.write_text("true")
with pytest.raises(pytest.fail.Exception, match="^fixture audit: unreadable or invalid input$"):
    check_fixture(fixture, policy_path=root / "synthetic-private-name.json")
"""
    result = subprocess.run([sys.executable, "-c", code], cwd=tmp_path,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == 0
    assert result.stdout == result.stderr == ""


def test_har_structural_findings(iot_fixture_check, tmp_path):
    import json
    path = tmp_path / "synthetic-fixture.HAR"
    header = {"name": "Authorization", "value": ""}
    cookie = {"name": "demo", "value": ""}
    document = {"log": {"entries": [{"request": {"headers": [header]},
                                      "response": {"cookies": [cookie]}}]}}
    path.write_text(json.dumps(document), encoding="utf-8")
    iot_fixture_check(path)
    header["value"] = cookie["value"] = "DEMO_VALUE"
    path.write_text(json.dumps(document), encoding="utf-8")
    with pytest.raises(pytest.fail.Exception) as err:
        iot_fixture_check(path)
    assert str(err.value) == "fixture audit findings: har-sensitive-header, har-unmasked-cookie"
    assert "DEMO_VALUE" not in str(err.value)


def test_har_malformed_structure(iot_fixture_check, tmp_path):
    path = tmp_path / "synthetic-fixture.har"
    path.write_text('{"log":{"entries":[{"request":null}]}}', encoding="utf-8")
    with pytest.raises(pytest.fail.Exception, match="unreadable or invalid") as err:
        iot_fixture_check(path)
    assert str(path) not in str(err.value)
