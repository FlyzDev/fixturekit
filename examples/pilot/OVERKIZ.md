# Overkiz post-obfuscation pilot

FixtureKit 0.1.0a1 was evaluated against the actual
[pyoverkiz obfuscation module](https://github.com/iMicknl/python-overkiz-api/blob/05269c8edb4360474d018159ce7d857520b8902b/pyoverkiz/obfuscate.py)
at commit 05269c8edb4360474d018159ce7d857520b8902b, using Python 3.12.14.
The accompanying JSON is independently constructed synthetic data, not a
device capture or an upstream fixture.

With the pinned upstream library available and the published FixtureKit
alpha installed, run from the FixtureKit checkout:

```python
import json
from pathlib import Path
from pyoverkiz.obfuscate import obfuscate_sensitive_data
from iot_fixturekit.audit import audit_json

data = json.loads(Path("examples/pilot/overkiz-style-setup.json").read_text())
assert "mac" in {f.rule for f in audit_json(data)}
masked = obfuscate_sensitive_data(data)
assert not audit_json(masked)
assert masked["devices"][0]["states"][2]["value"] == "closed"
masked["password"] = "SYNTHETIC_PASSWORD_SAMPLE"
assert "sensitive-field" in {f.rule for f in audit_json(masked)}
```

The pinned module was loaded directly for this local compatibility check.
The audit also verified the masked file without changing its bytes.

## Known gap

Generic auditing does not understand every protocol-specific field.
For example, a synthetic value in a core:SerialNumber state can pass the
generic audit even when it has not been masked. The upstream obfuscator
handles that state. Keep the upstream obfuscator and manual review;
FixtureKit is only an additional check for supported patterns and keys.

This is a narrow first-party compatibility test, not a full upstream test
suite, privacy guarantee, independent QA, or maintainer endorsement.
No actual device data was used.
