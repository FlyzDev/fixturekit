"""Fixed-input Alpha 9 packaging experiment; not a release builder.

Only retained, digest-pinned artifacts are accepted. No extraction,
publication, or modification of the original files.
"""
import argparse
import base64
import copy
import csv
import gzip
import hashlib
import io
from pathlib import Path
import tarfile
import zipfile

from compare_alpha9_windows import (
    WINDOWS, REFERENCE, GENERATED, META, RECORD, pinned, require, source, wheel,
)
from reproduce_alpha9 import WHEEL, SDIST, EPOCH

PINS = {
    "windows": WINDOWS,
    "published": REFERENCE,
    "macos": {WHEEL: REFERENCE[WHEEL], SDIST: "b0e434ce6f0081c9cb9cfad96e93529dfd19d4d8f50436514ba61131d46ff1f7"},
    "linux": {WHEEL: REFERENCE[WHEEL], SDIST: "531ac335325b3325bc361c1675f135cec8330f0da4ae91954094e92c4f4a38d0"},
}


def canonical_wheel(path, target):
    files, metadata = wheel(path)
    files[META] = files[META].replace(b"\r\n", b"\n")
    order = [name for name in files if name != RECORD] + [RECORD]
    rows = io.StringIO(newline="")
    writer = csv.writer(rows, lineterminator="\n")
    for name in order[:-1]:
        payload = files[name]
        digest = base64.urlsafe_b64encode(hashlib.sha256(payload).digest()).decode().rstrip("=")
        writer.writerow((name, "sha256=" + digest, str(len(payload))))
    writer.writerow((RECORD, "", ""))
    files[RECORD] = rows.getvalue().encode("utf-8")
    # Preserve reviewed member order and epoch timestamps. Set ZIP creator
    # and modes explicitly; use the release builder's compression level.
    with target.open("xb") as raw, zipfile.ZipFile(raw, "w") as z:
        for name in order:
            info = zipfile.ZipInfo(name, metadata[name].date_time)
            info.create_system = 3
            info.external_attr = 0x81b40000 if name == RECORD else 0x81a40000
            z.writestr(info, files[name], compress_type=zipfile.ZIP_DEFLATED,
                       compresslevel=6)
    validated, _ = wheel(target)
    require(validated == files, "canonical wheel content mismatch")


def canonical_source(path, target):
    members = source(path)
    with target.open("xb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw,
                           compresslevel=9, mtime=EPOCH) as compressed:
            with tarfile.open(fileobj=compressed, mode="w",
                              format=tarfile.PAX_FORMAT) as out:
                for name, (member, data) in members.items():
                    m = copy.copy(member)
                    m.mtime = EPOCH
                    m.pax_headers = {}
                    m.uid = m.gid = 0
                    m.uname = m.gname = ""
                    m.mode = 0o755 if m.isdir() else 0o644
                    if m.isfile():
                        if name in GENERATED:
                            data = data.replace(b"\r\n", b"\n")
                        m.size = len(data)
                        out.addfile(m, io.BytesIO(data))
                    else:
                        out.addfile(m)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in PINS:
        p.add_argument("--" + name, type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    args = p.parse_args()
    inputs = {}
    for name, pins in PINS.items():
        folder = getattr(args, name)
        inputs[name] = tuple(pinned(folder, f, pins) for f in (WHEEL, SDIST))
    args.output.mkdir(exist_ok=False)
    hashes = {}
    for name, (w, s) in inputs.items():
        target = args.output / name
        target.mkdir()
        canonical_wheel(w, target / WHEEL)
        canonical_source(s, target / SDIST)
        hashes[name] = tuple(hashlib.sha256((target / f).read_bytes()).hexdigest()
                             for f in (WHEEL, SDIST))
        print(name, *hashes[name])
    require(len(set(hashes.values())) == 1, "canonical artifacts differ")
    print("4/4 retained artifact pairs converge under one host")


if __name__ == "__main__":
    main()

