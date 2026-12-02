"""Create/check a local, unsigned CP287 native review bundle; never publish it."""
import argparse
import hashlib
import json
from pathlib import Path
import stat
import zipfile

from collect_studio_windows_notices import LOCAL, REMOTE, REVIEW, manifest as notice_manifest, validate

EXE = "FixtureKitStudio-P2-desktop.exe"
PINS = {
    EXE: "61ef5153ae1550712e538ee9dcaa9def0eac4277c14d16d99023fc2d0c1292d1",
    "inventory.json": "cb2aef7880775e8818e066dd6a2c3286ad4c2ace559695ffe129842c9f9f932f",
}
LIMIT = 16 * 1024 * 1024
README = b"""FixtureKit Studio Windows x64 - LOCAL REVIEW CANDIDATE
Unsigned; not a public release, installer, or security attestation.
Do not redistribute pending native advisory, redistribution, signing
and clean-host review. P2 ZipApp remains the public experimental option.
Evidence is first-party and bound to this exact executable digest.
"""


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    if not stat.S_ISREG(path.lstat().st_mode) or path.stat().st_size > LIMIT:
        raise ValueError("invalid review input")
    with path.open("rb") as f:
        data = f.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("review input too large")
    return data


def pins():
    result = dict(PINS)
    result.update({"notices/" + name: digest for name, (_, digest) in {**REMOTE, **LOCAL}.items()})
    result.update({"notices/REVIEW.txt": sha(REVIEW),
                   "notices/manifest.json": sha(notice_manifest()),
                   "README.txt": sha(README)})
    return result


def manifest(files):
    return (json.dumps({
        "schema_version": 1, "status": "HOLD", "kind": "unsigned-local-review-candidate",
        "source_revision": "ecb3ac72c442b40862aa7e257a3d3abe04909be1",
        "evidence_revision": "873cf32f4c904c91577473b6b89047bae48922ef",
        "platform": "windows-x64", "python": "3.14.10", "pyinstaller": "6.22.3",
        "open_gates": ["native advisories", "redistribution clearance", "code signing",
                       "clean-host acceptance", "independent review"],
        "files": {name: {"bytes": len(data), "sha256": sha(data)}
                  for name, data in sorted(files.items())},
    }, indent=2, sort_keys=True) + "\n").encode("utf-8")


def verify_files(files):
    expected = pins()
    if set(files) != set(expected):
        raise ValueError("unexpected review bundle inventory")
    if any(sha(files[name]) != digest for name, digest in expected.items()):
        raise ValueError("review bundle member mismatch")
    report = json.loads(files["inventory.json"])
    if report["executable_sha256"] != PINS[EXE] or report["executable_bytes"] != len(files[EXE]):
        raise ValueError("inventory not bound to executable")


def build(exe, inventory, notices, output):
    validate(notices)
    files = {EXE: read(exe), "inventory.json": read(inventory), "README.txt": README}
    for name in sorted(set(pins()) - set(files)):
        files[name] = read(notices / name.split("/", 1)[1])
    verify_files(files)
    files["manifest.json"] = manifest(files)
    with output.open("xb") as f, zipfile.ZipFile(f, "w") as z:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o644) << 16
            z.writestr(item, data, compress_type=zipfile.ZIP_STORED)
    return verify(output)


def verify(path):
    expected = set(pins()) | {"manifest.json"}
    with zipfile.ZipFile(path) as z:
        entries = z.infolist()
        if len(entries) != len(expected) or {i.filename for i in entries} != expected:
            raise ValueError("unexpected archive inventory")
        files = {}
        for i in entries:
            if i.file_size > LIMIT or i.compress_type != zipfile.ZIP_STORED:
                raise ValueError("unexpected archive member")
            if not stat.S_ISREG(i.external_attr >> 16):
                raise ValueError("nonregular archive member")
            files[i.filename] = z.read(i)
    recorded = files.pop("manifest.json")
    verify_files(files)
    if recorded != manifest(files):
        raise ValueError("manifest mismatch")
    return len(entries), sha(read(path))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    create = sub.add_parser("build")
    for name in ("exe", "inventory", "notices", "output"):
        create.add_argument(name, type=Path)
    check = sub.add_parser("verify")
    check.add_argument("archive", type=Path)
    args = p.parse_args()
    if args.command == "build":
        count, digest = build(args.exe, args.inventory, args.notices, args.output)
    else:
        count, digest = verify(args.archive)
    print(f"{count} exact members; SHA-256 {digest}; HOLD")


if __name__ == "__main__":
    main()

