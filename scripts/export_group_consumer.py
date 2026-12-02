"""Export the fixed synthetic mixed-profile starter as a deterministic ZIP."""
import argparse
from pathlib import Path
import stat
import zipfile

ROOT = Path(__file__).resolve().parents[1]
CI = ROOT / "examples/ci"
DEMO = CI / "mixed-fixtures"
PIN = ("iot-fixturekit==0.1.0a8 "
       "--hash=sha256:34c47a53d4d35b8614db7ab9f4af8c180c9fc3f9f588f2e9c3c30e6f2b2293ab\n")
SOURCES = {
    "README.md": CI / "PORTABLE.md",
    "LICENSE": ROOT / "LICENSE",
    "scripts/audit_tree.py": CI / "audit_tree.py",
    "scripts/audit_groups.py": CI / "audit_groups.py",
    ".github/workflows/fixture-audit.yml": CI / "fixture-audit-groups.yml",
    **{name: DEMO / name for name in (
        "fixturekit.json", "fixtures/general/device.json",
        "fixtures/tuya/device.json", "fixtures/plugwise/device.xml",
        "fixtures/shelly/device.json", "policies/shelly.json")},
}
MAX_MEMBER = 256 * 1024
CURRENT_WORKFLOW_PIN = 'iot-fixturekit==0.1.0a10 --hash=sha256:9fd5b812c199084a924003c885a41a7294696a27bb3163d3d0e9f9e7e2edaf8b'

PINS = {"a8": PIN, "a9": (
    "iot-fixturekit==0.1.0a9 "
    "--hash=sha256:f07ea7f6a5cf6985ecb8216639d7ede2c4ba840f50bb7f464ac13e8afc642288\n"
)}



def export(output, version="a8"):
    if version not in PINS:
        raise ValueError("unsupported starter version")
    members = {"requirements.txt": PINS[version].encode("ascii")}
    for name, source in SOURCES.items():
        info = source.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_size > MAX_MEMBER:
            raise ValueError("invalid starter source")
        data = source.read_bytes()
        if len(data) > MAX_MEMBER:
            raise ValueError("starter member limit")
        # Keep historical portable archives independent of the current workflow pin.
        if name == ".github/workflows/fixture-audit.yml":
            current = CURRENT_WORKFLOW_PIN.encode("ascii")
            if data.count(current) != 1:
                raise ValueError("unexpected current workflow pin")
            data = data.replace(current, PINS[version].strip().encode("ascii"))
        elif version == "a8" and name == "README.md":
            data = data.replace(b"Alpha 9", b"Alpha 8")
        members[name] = data
    with Path(output).open("xb") as handle, zipfile.ZipFile(handle, "w") as archive:
        for name, data in sorted(members.items()):
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_STORED)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--version", choices=tuple(PINS), default="a8")
    args = parser.parse_args(argv)
    try:
        export(args.output, args.version)
    except (OSError, ValueError):
        parser.exit(2, "mixed-profile starter export failed\n")


if __name__ == "__main__":
    main()
