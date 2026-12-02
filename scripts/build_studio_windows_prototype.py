"""Build a local Windows x64 Studio P2 native prototype; not a release publisher."""
import argparse
import hashlib
from pathlib import Path
import platform
import subprocess
import sys
import zipfile

P2_SHA256 = "a094089f90fcdbb76823d9a23298dd9270441e328fee4a12c0e9413bd476edd2"
LAUNCHER = '''"""Frozen desktop launcher and explicit local acceptance probes."""
import argparse
from pathlib import Path
import tempfile
import sys

from examples.studio import desktop, desktop_workspace, desktop_history
import tkinter as tk
from tkinter import ttk, messagebox


def smoke(gui=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if not gui:
            history, a, b = desktop_workspace.create_demo_workspace(root / "workspace")
            assert len(desktop_history.open_history(history)) == 2
            assert "new-error" in desktop.markdown(desktop.compare(a, b))
            desktop.save_comparison(a, b, root / "comparison.html")
            if sys.stdout is not None:
                print("Frozen workspace/verification/export PASS")
            return 0

        class Dialogs:
            def askdirectory(self, **kwargs):
                return str(root)
            def asksaveasfilename(self, **kwargs):
                return str(root / "comparison.html")

        class Messages:
            def showerror(self, *args, **kwargs):
                raise AssertionError(args)

        def widgets(w):
            for child in w.winfo_children():
                yield child
                yield from widgets(child)

        window = tk.Tk()
        try:
            window.withdraw()
            ui = desktop.build_window(window, tk, ttk, Dialogs(), Messages())
            buttons = {w.cget("text"): w for w in widgets(window) if isinstance(w, ttk.Button)}
            buttons["Create demo workspace"].invoke()
            assert "Not evidence of a real regression" in ui["preview"].get("1.0", "end")
            buttons["Snapshot history"].invoke()
            table = next(w for w in widgets(window) if isinstance(w, ttk.Treeview))
            assert table.get_children() == ("authored-current", "historical-baseline")
            buttons["Save comparison"].invoke()
            assert (root / "comparison.html").is_file()
            window.update_idletasks()
            if sys.stdout is not None:
                print("Frozen actual Tk workspace/history/export PASS", tk.TkVersion)
        finally:
            window.destroy()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--gui-smoke", action="store_true")
    parser.add_argument("--diagnostic-file", type=Path,
                        help="New local probe result file; no raw exceptions or paths")
    args = parser.parse_args()
    if args.diagnostic_file and not (args.self_test or args.gui_smoke):
        return 2
    desktop_workspace.DOCS = Path(sys._MEIPASS) / "docs"
    if args.self_test or args.gui_smoke:
        handle = None
        try:
            if args.diagnostic_file:
                handle = args.diagnostic_file.open("x", encoding="utf-8", newline="\\n")
            result = smoke(args.gui_smoke)
            if handle:
                handle.write("PASS\\n" if result == 0 else "ERROR\\n")
            return result
        except Exception:
            if handle:
                handle.write("ERROR\\n")
            return 2
        finally:
            if handle:
                handle.close()
    try:
        result = desktop.main([])
    except Exception:
        result = 2
    if result:
        try:
            messagebox.showerror("FixtureKit Studio",
                                 "Desktop startup failed. Check the local graphical session.")
        except tk.TclError:
            pass
    return result


if __name__ == "__main__":
    sys.exit(main())
'''


VERSION_INFO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=(0, 2, 0, 0), prodvers=(0, 2, 0, 0),
                    mask=0x3f, flags=0x2, OS=0x40004, fileType=0x1,
                    subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('FileDescription', 'FixtureKit Studio experimental offline desktop'),
      StringStruct('FileVersion', '0.2.0.0'),
      StringStruct('ProductName', 'FixtureKit Studio'),
      StringStruct('ProductVersion', 'P2 experimental'),
      StringStruct('Comments', 'Unsigned local prototype; not the published Core package')
    ])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--windowed", action="store_true", help="Build experimental GUI subsystem variant")
    parser.add_argument("--notices-dir", type=Path, help="Verified draft third-party notice bundle")
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().upper() not in ("AMD64", "X86_64"):
        parser.error("Windows x64 only")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != P2_SHA256:
        parser.error("P2 archive digest mismatch")
    extra_data = []
    if args.notices_dir is not None:
        from collect_studio_windows_notices import validate
        validate(args.notices_dir)
        extra_data = ["--add-data", str(args.notices_dir.resolve()) + ";third_party_notices"]
    output = args.output.resolve()
    output.mkdir(exist_ok=False)
    source = output / "source"
    source.mkdir()
    # Exact known archive digest; only trusted source/resources are extracted.
    with zipfile.ZipFile(args.archive) as z:
        for name in z.namelist():
            if name.startswith(("examples/", "docs/")) or name == "LICENSE":
                target = source / name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as f:
                    f.write(z.read(name))
    launcher = source / "native_launcher.py"
    launcher.write_text(LAUNCHER, encoding="utf-8")
    name = "FixtureKitStudio-P2-desktop" if args.windowed else "FixtureKitStudio-P2-experimental"
    version = source / "version.txt"
    version.write_text(VERSION_INFO, encoding="utf-8")
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--onefile", "--noupx",
        "--windowed" if args.windowed else "--console",
        "--name", name, "--version-file", str(version),
        "--distpath", str(output / "dist"), "--workpath", str(output / "build"),
        "--specpath", str(output), "--paths", str(source),
        "--add-data", str(source / "docs") + ";docs",
        "--add-data", str(source / "LICENSE") + ";.",
        *extra_data, str(launcher),
    ], cwd=source, check=True)
    executable = output / "dist" / (name + ".exe")
    print("EXE", executable.stat().st_size, hashlib.sha256(executable.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

