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
from tkinter import ttk


def smoke(gui=False):
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        if not gui:
            history, a, b = desktop_workspace.create_demo_workspace(root / "workspace")
            assert len(desktop_history.open_history(history)) == 2
            assert "new-error" in desktop.markdown(desktop.compare(a, b))
            desktop.save_comparison(a, b, root / "comparison.html")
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
            print("Frozen actual Tk workspace/history/export PASS", tk.TkVersion)
        finally:
            window.destroy()
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--self-test", action="store_true")
    group.add_argument("--gui-smoke", action="store_true")
    args = parser.parse_args()
    desktop_workspace.DOCS = Path(sys._MEIPASS) / "docs"
    if args.self_test or args.gui_smoke:
        return smoke(args.gui_smoke)
    return desktop.main([])


if __name__ == "__main__":
    sys.exit(main())
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if sys.platform != "win32" or platform.machine().upper() not in ("AMD64", "X86_64"):
        parser.error("Windows x64 only")
    if hashlib.sha256(args.archive.read_bytes()).hexdigest() != P2_SHA256:
        parser.error("P2 archive digest mismatch")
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
    subprocess.run([
        sys.executable, "-m", "PyInstaller", "--onefile", "--noupx", "--console",
        "--name", "FixtureKitStudio-P2-experimental",
        "--distpath", str(output / "dist"), "--workpath", str(output / "build"),
        "--specpath", str(output), "--paths", str(source),
        "--add-data", str(source / "docs") + ";docs",
        "--add-data", str(source / "LICENSE") + ";.",
        str(launcher),
    ], cwd=source, check=True)
    executable = output / "dist" / "FixtureKitStudio-P2-experimental.exe"
    print("EXE", executable.stat().st_size, hashlib.sha256(executable.read_bytes()).hexdigest())


if __name__ == "__main__":
    main()

