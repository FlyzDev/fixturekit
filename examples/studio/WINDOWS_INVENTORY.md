# Native Windows prototype inventory — checkpoint 285

Exact CP284 executable SHA-256:
ac8284325c1c02a296ef27ade3ae82a2d9acf8516a51cbad40497d89c3c1afcb.
Read-only CArchive inspection: 964 entries (954 b, 5 m, 4 s, 1 z),
133 PYZ modules including 17 first-party package/module names, and
155 base_library.zip entries. Fourteen DLL/PYD entries have individual
SHA-256, PE file version and import inventory in the local JSON evidence.
Inventory SHA-256:
3eea6e211314567274446688cb20dca7711edfe654966457f0cb5fab052e7197.
Reproduce using scripts/inventory_studio_windows_prototype.py with the
reviewed build environment, exact EXE and a new JSON output path.

| Runtime component | Observed version or evidence | Review status |
| --- | --- | --- |
| CPython and eight extension modules | Python 3.12.10; PE 3.12.10150.1013 | Update required; Python LICENSE.txt exists in host installation, not bundled |
| OpenSSL libcrypto-3.dll | 3.0.16.0 | Update required; license/notice verification open |
| Tcl/Tk DLLs | PE file version 8.6.2.15; Tk 8.6 | Exact upstream patch level and notice coverage open |
| zlib1.dll | 1.3.1.0 | License and advisory review open |
| Visual C++ runtime | 14.42.34438.0 | Redistribution terms review open |
| PyInstaller bootloader and bootstrap | 6.22.3 | COPYING.txt exists in build wheel; bundled notice absent |
| FixtureKit | exact P2 archive | Apache-2.0 LICENSE present |

Only LICENSE and _tk_data/license.terms matched notice names in the
outer archive. This is not a complete legal license assessment. Static
and transitive components (including compression and decimal code)
need identification. The Python package advisory scan matched all seven
locked packaging wheels without skipped entries or known findings.
That scan does not cover CPython, OpenSSL, Tcl/Tk, Windows DLLs or the
native executable's behavior.

Official Python 3.12.16 release notes identify 3.12.10 as the last
binary installer release for 3.12 and subsequent releases as security
fixes only: https://www.python.org/downloads/release/python-31216/.
OpenSSL 3.0.16 has been superseded by later releases:
https://openssl-library.org/news/openssl-3.0-notes/.
OpenSSL 3.0 public support ended in September 2026:
https://mirror.openssl-library.org/post/2026-09-16-eol30/.
Prioritize a supported, patched Windows Python runtime and repeat the
native inventory rather than publishing this exact build. No claim of
exploitability or comprehensive CVE coverage is made. Native release HOLD.
