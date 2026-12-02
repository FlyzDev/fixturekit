"""Read-only inventory of the known Windows prototypes (no executable launch)."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path
import zipfile

EXPECTED = "ac8284325c1c02a296ef27ade3ae82a2d9acf8516a51cbad40497d89c3c1afcb"


KNOWN = {EXPECTED, "e5bee2a499904cfb3bb9c4902832209eb27f105dd25438ba84142f04c7ad96e4", "61ef5153ae1550712e538ee9dcaa9def0eac4277c14d16d99023fc2d0c1292d1"}


def inventory(executable):
    from PyInstaller.archive.readers import CArchiveReader
    import pefile
    raw = executable.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest not in KNOWN:
        raise ValueError("prototype digest mismatch")
    archive = CArchiveReader(str(executable))
    records = []
    binaries = []
    for name, entry in sorted(archive.toc.items()):
        data = archive.extract(name)
        row = {"name": name.replace("\\", "/"), "kind": entry[-1],
               "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}
        records.append(row)
        if name.lower().endswith((".dll", ".pyd")):
            pe = pefile.PE(data=data, fast_load=True)
            try:
                pe.parse_data_directories(directories=[
                    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_RESOURCE"],
                    pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]])
                versions = getattr(pe, "VS_FIXEDFILEINFO", [])
                v = versions[0] if versions else None
                version = (f"{v.FileVersionMS >> 16}.{v.FileVersionMS & 65535}."
                           f"{v.FileVersionLS >> 16}.{v.FileVersionLS & 65535}") if v else None
                binaries.append({**row, "file_version": version,
                                 "imports": sorted(i.dll.decode("ascii", "replace")
                                                   for i in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []))})
            finally:
                pe.close()
    pyz = archive.open_embedded_archive("PYZ.pyz")
    modules = sorted(pyz.toc)
    with zipfile.ZipFile(io.BytesIO(archive.extract("base_library.zip"))) as z:
        standard = sorted(z.namelist())
    return {"schema_version": 1, "scope": "exact local prototype, not vulnerability attestation",
            "executable_sha256": digest, "executable_bytes": len(raw),
            "archive_types": dict(Counter(r["kind"] for r in records)),
            "archive": records, "native_binaries": binaries, "pyz_modules": modules,
            "base_library_members": standard,
            "notice_candidates": [r["name"] for r in records if any(
                token in r["name"].lower() for token in ("license", "copying", "notice"))]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("executable", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = inventory(args.executable)
    with args.output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2, sort_keys=True)
        f.write("\n")
    print("Archive", len(result["archive"]), "PYZ", len(result["pyz_modules"]),
          "Base library", len(result["base_library_members"]))
    print(json.dumps(result["native_binaries"], indent=2))
    print("Notice candidates", result["notice_candidates"])


if __name__ == "__main__":
    main()

