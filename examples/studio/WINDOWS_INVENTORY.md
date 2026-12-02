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

## Checkpoint 286: refreshed runtime

Official Python 3.14.10 x64 installer SHA-256
92480239264744fe0386a1bd8275786fefa126e3129e56a68e22b52c73329965
matched python.org release metadata; Authenticode Valid, Python Software
Foundation. Separate per-user target directory, no PATH or file
association changes requested. Existing python command remains 3.12.10;
py launcher now defaults to registered 3.14.10. Seven existing build
wheels installed offline with hashes; pip check and both frozen probes
passed. New EXE 12499729 bytes, SHA-256
e5bee2a499904cfb3bb9c4902832209eb27f105dd25438ba84142f04c7ad96e4.
Inventory 42 outer entries, 157 PYZ modules, 155 base-library entries;
18 DLL/PYD entries, including OpenSSL crypto/ssl 3.5.9.0, Python
3.14.10150.1013, zlib 1.3.2.0, Tcl/Tk PE 9.0.2.4 (Tcl runtime 9.0.4),
libtommath without PE version. Inventory JSON SHA-256
006f8379e853f34afd4d433dcfd19573e39c8c6eb85811b05c946ac9f1068e05.
Only outer LICENSE notice candidate; Tcl/Tk resources may be embedded
in DLLs; complete notice and advisory review remains open. No public EXE.

## Checkpoint 287: pinned draft notices

The exact installed Python 3.14.10 and PyInstaller 6.22.3 license
files and 14 license texts from the CPython v3.14.10 source-dependency
revisions are pinned by SHA-256 in scripts/collect_studio_windows_notices.py.
Runtime Tcl and Tk both report 9.0.4, OpenSSL 3.5.9, mpdecimal 4.0.0;
Python zlib reports 1.3.1.zlib-ng, distinct from the native zlib1.dll
file version 1.3.2.0. Source dependency list: https://github.com/python/cpython/blob/v3.14.10/PCbuild/get_externals.bat.
The collection has 16 license texts, REVIEW.txt and manifest.json.
Manifest SHA-256 8b9c74778c1647cd339ab4f01723fc222ee0f03b9e37fc50c97afb8b762e147c.
Use the exact Windows build environment to run the collector with
a new output directory; then pass --notices-dir to the existing
build script. All 18 embedded files were compared byte-for-byte with
the verified draft bundle. Native EXE 12569382 bytes, SHA-256
61ef5153ae1550712e538ee9dcaa9def0eac4277c14d16d99023fc2d0c1292d1.
Frozen self-test and Tk GUI smoke both passed. The build still lacks
redistribution clearance for the VC runtime, full static dependency
provenance and notice review, native advisory review and signing.
This is not a complete legal assessment; public native release HOLD.

## Checkpoint 288: exact executable security observations

CP287 SHA-256 remained unchanged. Inventory SHA-256
cb2aef7880775e8818e066dd6a2c3286ad4c2ace559695ffe129842c9f9f932f.
60 outer entries, 157 PYZ modules and 155 base-library entries.
Compared with CP286: 18 notice files added, none removed, all 18
native binary records exact, all PYZ module names unchanged. The only
changed common outer member was base_library.zip; all 155 decompressed
member bytes and reviewed metadata (timestamps, compression type/size,
CRC, attributes, creator and flags) matched. Member ordering and header
offsets differ, so exact executable reproduction is not established.
PE x64 GUI subsystem; DllCharacteristics 0xc160 includes ASLR, DEP,
high entropy VA and CFG flags. These are header observations, not a
comprehensive mitigation validation. Manifest requests asInvoker and
uiAccess=false. Windows Defender service, antivirus and real-time
protection enabled, signatures 1.463.572.0. Custom scan command for
the exact EXE completed; no matching new detections in the queried
window, and the EXE hash remained exact. This is not an independent
malware analysis or assurance of safety. Authenticode NotSigned.
Native advisory coverage, license clearance, clean-host acceptance
and signing remain open. No new native public distribution.

## Checkpoint 289: local native review bundle

The exact CP287 EXE, CP288 inventory, 18 pinned notice files,
README and canonical manifest are packaged in a 22-member ZIP.
Exporter/verifier: scripts/export_studio_windows_review.py.
Two builds from identical input matched byte-for-byte on desktop-2080;
modified README content was rejected. Archive 12801731 bytes, SHA-256
dddd215924107c6c4c1e539389ee7ccb34a5e7c39e6bc224dd797caed64faf0e.
Manifest explicitly holds native publication, binds known source and
evidence revisions and records all member hashes. This demonstrates
repeatability of the review ZIP, not reproducibility of the EXE itself.
Local unsigned evidence only; no public release or legal/security clearance.
