# Windows x64 desktop prototype (local only)

The experimental native P2 prototype embeds CPython and Tcl/Tk using
PyInstaller 6.22.3. It is not a published installer or signed release.
The portable P2 ZipApp remains the supported experimental download.

Build only in a trusted Windows x64 Python 3.12 environment. Use a
dedicated build venv, verify the P2 input hash and reviewed wheel lock.
From a trusted source checkout in PowerShell:

    python -m venv studio-native-build-env
    .\studio-native-build-env\Scripts\python.exe -m pip --isolated install --index-url https://pypi.org/simple --only-binary=:all: --require-hashes -r requirements/locks/studio-windows-prototype.txt
    .\studio-native-build-env\Scripts\python.exe scripts/build_studio_windows_prototype.py docs/downloads/fixturekit-studio-desktop-p2.pyz studio-native-build

The output directory must be new. The prototype has a console for
diagnostics and opens its local Tk desktop when invoked without
arguments. Two explicit acceptance probes run against temporary demo
workspaces:

    .\studio-native-build\dist\FixtureKitStudio-P2-experimental.exe --self-test
    .\studio-native-build\dist\FixtureKitStudio-P2-experimental.exe --gui-smoke

First-party Windows 10 x64 acceptance on Python 3.12.10/Tk 8.6:
10,554,240 bytes, SHA-256
5c1b9252d3f9d23067328abe044c890989ddc04cc116ca8bc35a1d6fa4dfe9c2.
Both probes passed, including real Tk widget callbacks with stubbed
dialogs. The non-GUI probe also passed with Python removed from PATH
and PYTHONHOME/PYTHONPATH unset. This does not substitute for testing
a fresh Windows host without Python installed.

The prototype is unsigned, not independently security-audited, and
not established as reproducible. The build lock covers seven packaging
wheels, not the host interpreter, bootstrap pip, OS or all bundled
native files. Full third-party license/notice inventory, advisory
review, executable contents review, signing and clean-host testing
are required before public native distribution. No antivirus bypass or
security-setting changes are required or proposed. Do not publish the
prototype as a supported release.

## Windowed variant (checkpoint 284)

Use a new output directory and append --windowed to the build command.
The resulting FixtureKitStudio-P2-desktop.exe uses the Windows GUI
subsystem and carries experimental product metadata (file version
0.2.0.0, product version P2 experimental, not the Core version).
The console variant remains available. Explicit probes can write a
new local --diagnostic-file containing only PASS or ERROR. Existing
files are not overwritten; no automatic telemetry or raw paths.
On Windows, use Start-Process -Wait -PassThru for GUI exit codes.
The windowed build measured 10,551,376 bytes, SHA-256
ac8284325c1c02a296ef27ade3ae82a2d9acf8516a51cbad40497d89c3c1afcb.
Both frozen probes passed. The product metadata and PE GUI subsystem
were checked. Still unsigned and not publicly distributed.
