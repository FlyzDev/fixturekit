"""Collect a pinned, explicitly incomplete notice bundle for the CP286 native prototype."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import sys
import urllib.request

BASE = "https://raw.githubusercontent.com/python/cpython-source-deps/"
# These are the source dependency revisions named by CPython v3.14.10 PCbuild/get_externals.bat.
REMOTE = {
    "OpenSSL-LICENSE.txt": ("openssl-3.5.9/LICENSE.txt", "7d5450cb2d142651b8afa315b5f238efc805dad827d91ba367d8516bc9d49e7a"),
    "Tcl-license.terms": ("tcl-9.0.4.0/license.terms", "c0a69a2bfd757361ec7e6143973b103c90409316b49e9c88db26ad6388e79f16"),
    "LibTomMath-LICENSE.txt": ("tcl-9.0.4.0/libtommath/LICENSE", "2fa64b163659f41965c9815882a8296d3d03ff546b76153e11445f9bdecf955a"),
    "Tk-license.terms": ("tk-9.0.4.1/license.terms", "2cde822b93ca16ae535c954b7dfe658b4ad10df2a193628d1b358f1765e8b198"),
    "mpdecimal-COPYRIGHT.txt": ("mpdecimal-4.0.0/COPYRIGHT.txt", "2713324211652ce4a60e6e21e54f9dc3004299e591b0933a352f1a89c5fb53c2"),
    "XZ-COPYING.txt": ("xz-5.2.5/COPYING", "bcb02973ef6e87ea73d331b3a80df7748407f17efdb784b61b47e0e610d3bb5c"),
    "XZ-GPLv2.txt": ("xz-5.2.5/COPYING.GPLv2", "8177f97513213526df2cf6184d8ff986c675afb514d4e68a404010521b880643"),
    "XZ-GPLv3.txt": ("xz-5.2.5/COPYING.GPLv3", "8ceb4b9ee5adedde47b31e975c1d90c73ad27b6b165a1dcd80c7c545eb65b903"),
    "XZ-LGPLv2.1.txt": ("xz-5.2.5/COPYING.LGPLv2.1", "dc626520dcd53a22f727af3ee42c770e56c97a64fe3adb063799d8ab032fe551"),
    "zlib-ng-LICENSE.txt": ("zlib-ng-2.2.4/LICENSE.md", "6c9f0d975b41afaa34d22f55bb8986ce69e5cb7ad327cb2b28820cd425edf5ee"),
    "zlib-LICENSE.txt": ("tcl-9.0.4.0/compat/zlib/LICENSE", "e32ff4e00d9d94930537635291da39e7e612703334bf6fde8c7f1686fe8a45a2"),
    "zstd-BSD-LICENSE.txt": ("zstd-1.5.7/LICENSE", "7055266497633c9025b777c78eb7235af13922117480ed5c674677adc381c9d8"),
    "zstd-COPYING.txt": ("zstd-1.5.7/COPYING", "f9c375a1be4a41f7b70301dd83c91cb89e41567478859b77eef375a52d782505"),
    "bzip2-LICENSE.txt": ("bzip2-1.0.8/LICENSE", "c6dbbf828498be844a89eaa3b84adbab3199e342eb5cb2ed2f0d4ba7ec0f38a3"),
}
LOCAL = {
    "Python-LICENSE.txt": ("CPython 3.14.10 installed LICENSE.txt", "935cf13e19f8c31b497d20b05d73623431a226b230c3599bc30fa3348979bc68"),
    "PyInstaller-COPYING.txt": ("PyInstaller 6.22.3 wheel licenses/COPYING.txt", "0598064c7d2718e38d7914a7d08343b2fa008e3bea9ebba2aa7a6ffa5900dd64"),
}
REVIEW = b"""DRAFT third-party notices for the local experimental Windows build.
This bundle is not a legal clearance or permission to distribute.
Source-level license texts are pinned to the CPython dependency list;
their presence does not prove exact compiled component provenance.
Visual C++ runtime redistribution entitlement and terms remain open.
PyInstaller bootloader third-party/static dependencies, complete
copyright/notice coverage and exact native component provenance need
review. No native public release is authorized by this bundle.
"""
LIMIT = 256 * 1024


def sha(data):
    return hashlib.sha256(data).hexdigest()


def manifest():
    rows = {name: {"source": BASE + path, "sha256": digest}
            for name, (path, digest) in REMOTE.items()}
    rows.update({name: {"source": source, "sha256": digest}
                 for name, (source, digest) in LOCAL.items()})
    rows["REVIEW.txt"] = {"source": "FixtureKit draft review statement", "sha256": sha(REVIEW)}
    return (json.dumps({"schema_version": 1, "status": "incomplete-review", "files": rows},
                       indent=2, sort_keys=True) + "\n").encode("utf-8")


def validate(directory):
    root = Path(directory)
    expected = {name: digest for name, (_, digest) in {**REMOTE, **LOCAL}.items()}
    expected.update({"REVIEW.txt": sha(REVIEW), "manifest.json": sha(manifest())})
    if root.is_symlink() or not root.is_dir() or {p.name for p in root.iterdir()} != set(expected):
        raise ValueError("unexpected notice bundle inventory")
    for name, digest in expected.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or path.stat().st_size > LIMIT:
            raise ValueError("invalid notice file")
        if sha(path.read_bytes()) != digest:
            raise ValueError("notice digest mismatch")
    return len(expected)


def collect(directory):
    if sys.platform != "win32" or sys.version_info[:3] != (3, 14, 10):
        raise ValueError("requires exact Windows Python 3.14.10 build environment")
    dist = importlib.metadata.distribution("pyinstaller")
    if dist.version != "6.22.3":
        raise ValueError("unexpected PyInstaller version")
    copying = next(f for f in dist.files if str(f).replace("\\", "/").endswith(".dist-info/licenses/COPYING.txt"))
    files = {
        "Python-LICENSE.txt": (Path(sys.base_prefix) / "LICENSE.txt").read_bytes(),
        "PyInstaller-COPYING.txt": Path(dist.locate_file(copying)).read_bytes(),
    }
    for name, (path, digest) in REMOTE.items():
        with urllib.request.urlopen(BASE + path, timeout=20) as response:
            data = response.read(LIMIT + 1)
        if len(data) > LIMIT or sha(data) != digest:
            raise ValueError("remote notice digest mismatch")
        files[name] = data
    for name, (_, digest) in LOCAL.items():
        if sha(files[name]) != digest:
            raise ValueError("installed notice digest mismatch")
    files.update({"REVIEW.txt": REVIEW, "manifest.json": manifest()})
    root = Path(directory)
    root.mkdir(exist_ok=False)
    for name, data in sorted(files.items()):
        with (root / name).open("xb") as f:
            f.write(data)
    return validate(root)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    count = validate(args.directory) if args.check else collect(args.directory)
    print(f"{count} pinned notice bundle files verified; review incomplete")


if __name__ == "__main__":
    main()

