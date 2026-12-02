"""Compare the retained Alpha 9 Windows build with the exact published artifacts.

Diagnostic comparison only: no archive rewriting, extraction or release.
"""
import argparse
import base64
import csv
import hashlib
import io
from pathlib import Path
import tarfile
import zipfile

from reproduce_alpha9 import WHEEL, SDIST, WHEEL_SHA256, SDIST_SHA256

WINDOWS = {
    WHEEL: "ef72df869d156861d07dde1826da4d19894310c40d57dc3fcb6c1b6dad18a10b",
    SDIST: "06073508815ca11f95e121e6ec6ebec1856d481deb975160c640725765c20509",
}
REFERENCE = {WHEEL: WHEEL_SHA256, SDIST: SDIST_SHA256}
ROOT = "iot_fixturekit-0.1.0a9"
DIST = ROOT + ".dist-info/"
RECORD = DIST + "RECORD"
META = DIST + "METADATA"
GENERATED = {ROOT + "/" + name for name in (
    "PKG-INFO", "setup.cfg", "src/iot_fixturekit.egg-info/PKG-INFO"
)}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pinned(folder, name, pins):
    p = folder / name
    require(hashlib.sha256(p.read_bytes()).hexdigest() == pins[name],
            "unexpected artifact digest")
    return p


def wheel(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(set(names)), "duplicate wheel member")
        files = {name: z.read(name) for name in names}
        rows = list(csv.reader(io.StringIO(files[RECORD].decode("utf-8"), newline="")))
        require(len(rows) == len(files) and all(len(row) == 3 for row in rows),
                "invalid wheel record")
        require({row[0] for row in rows} == set(files), "record inventory mismatch")
        for name, digest, size in rows:
            if name == RECORD:
                require(not digest and not size, "invalid record self-entry")
            else:
                expected = base64.urlsafe_b64encode(hashlib.sha256(files[name]).digest()).decode().rstrip("=")
                require(digest == "sha256=" + expected and size == str(len(files[name])),
                        "wheel record mismatch")
        return files, {i.filename: i for i in z.infolist()}


def source(path):
    with tarfile.open(path, "r:gz") as t:
        members = t.getmembers()
        require(len(members) == len({m.name for m in members}), "duplicate source member")
        require(all(m.isfile() or m.isdir() for m in members), "unexpected source member type")
        return {m.name: (m, t.extractfile(m).read() if m.isfile() else None) for m in members}


def compare(actual, reference):
    a, ai = wheel(pinned(actual, WHEEL, WINDOWS))
    b, bi = wheel(pinned(reference, WHEEL, REFERENCE))
    require(a.keys() == b.keys(), "wheel member inventory mismatch")
    require({n for n in a if a[n] != b[n]} == {META, RECORD}, "unexpected wheel content difference")
    require(a[META].replace(b"\r\n", b"\n") == b[META], "wheel metadata differs beyond line endings")
    for n in a:
        x, y = ai[n], bi[n]
        require((x.create_system, y.create_system) == (0, 3), "unexpected ZIP creator")
        require((x.external_attr, y.external_attr) ==
                ((0x81b40000, 0x81b40000) if n == RECORD else (0x81b60000, 0x81a40000)),
                "unexpected ZIP permissions")
        require((x.date_time, x.compress_type) == (y.date_time, y.compress_type),
                "unexpected ZIP timestamp/compression difference")
    print("Wheel: 15/15 member names, both RECORD tables valid, 13 unchanged members; metadata CRLF-only")
    a = source(pinned(actual, SDIST, WINDOWS))
    b = source(pinned(reference, SDIST, REFERENCE))
    require(a.keys() == b.keys(), "source member inventory mismatch")
    changed = {n for n in a if a[n][1] != b[n][1]}
    require(changed == GENERATED, "unexpected source content difference")
    for n, (m, data) in a.items():
        other, original = b[n]
        require(m.type == other.type, "source member type difference")
        require((m.mode, other.mode) == ((0o777, 0o755) if m.isdir() else (0o666, 0o644)),
                "unexpected source permissions")
        if n in GENERATED:
            require(data.replace(b"\r\n", b"\n") == original, "source metadata differs beyond line endings")
    print("Source: 137/137 member names/types, 113 unchanged file contents, 3 generated CRLF-only differences")
    print("Reviewed differences confirmed; byte reproduction remains FAIL")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("windows", type=Path)
    p.add_argument("published", type=Path)
    args = p.parse_args()
    compare(args.windows, args.published)


if __name__ == "__main__":
    main()

