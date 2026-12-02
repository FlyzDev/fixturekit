"""Experimental local desktop interface for verified offline Studio reports."""
import argparse
from pathlib import Path
import sys

from .compare_collections import compare, markdown
from .comparison_view import render
from .export_summary import export
from .history import canonical
from .verify_collection import verify_with_reports

ERRORS = (OSError, ValueError, TypeError, KeyError, RecursionError)


def inspect_collection(directory):
    return export(directory)


def save_new(path, text):
    with Path(path).open("xb") as f:
        f.write(text.encode("utf-8"))


def save_dashboard(directory, output):
    result, reports = verify_with_reports(directory)
    files = canonical(result, reports)
    with Path(output).open("xb") as f:
        f.write(files["dashboard.html"])


def save_comparison(baseline, current, output):
    save_new(output, render(compare(baseline, current)))


def build_window(root, tk, ttk, dialogs, messages):
    """Create the interface without starting the event loop."""
    root.title("FixtureKit Studio · Offline workspace")
    root.geometry("900x680")
    root.minsize(520, 420)
    frame = ttk.Frame(root, padding=20)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)
    ttk.Label(frame, text="FixtureKit Studio", font=("TkDefaultFont", 20, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w")
    ttk.Label(frame, text="Experimental · Verified offline collections · No live execution").grid(
        row=1, column=0, columnspan=3, sticky="w", pady=(0, 16))
    baseline = tk.StringVar()
    current = tk.StringVar()
    status = tk.StringVar(value="Choose collections or create a demonstration workspace.")
    demo_history = None

    def choose(variable):
        value = dialogs.askdirectory(parent=root, mustexist=True)
        if value:
            variable.set(value)
            status.set("Selection changed. Verify before exporting.")

    def selection(variable):
        value = variable.get()
        if not value:
            raise ValueError("no collection selected")
        return Path(value)

    for row, label, variable in ((2, "Baseline", baseline), (3, "Current", current)):
        ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 8), pady=4)
        ttk.Entry(frame, textvariable=variable).grid(row=row, column=1, sticky="ew", pady=4)
        ttk.Button(frame, text="Browse…", command=lambda v=variable: choose(v)).grid(
            row=row, column=2, padx=(8, 0), pady=4)

    actions = ttk.Frame(frame)
    actions.grid(row=4, column=0, columnspan=3, sticky="ew", pady=12)
    for col in range(3):
        actions.columnconfigure(col, weight=1)
    preview = tk.Text(frame, wrap="word", height=16, padx=10, pady=10, state="disabled")
    preview.grid(row=5, column=0, columnspan=2, sticky="nsew")
    scrollbar = ttk.Scrollbar(frame, orient="vertical", command=preview.yview)
    scrollbar.grid(row=5, column=2, sticky="nsw")
    preview.configure(yscrollcommand=scrollbar.set)
    frame.rowconfigure(5, weight=1)
    ttk.Label(frame, textvariable=status, wraplength=480).grid(
        row=6, column=0, columnspan=3, sticky="w", pady=(12, 0))

    def show(text):
        preview.configure(state="normal")
        preview.delete("1.0", "end")
        preview.insert("1.0", text)
        preview.configure(state="disabled")

    def guarded(action):
        try:
            action()
        except ERRORS:
            show("No verified result available for this operation.")
            status.set("Operation failed. Check collection integrity, scope and output location.")
            messages.showerror("Studio", status.get(), parent=root)

    def inspect(variable):
        show(inspect_collection(selection(variable)))
        status.set("Collection verified. Report status is not execution provenance.")

    def compare_selected():
        show(markdown(compare(selection(baseline), selection(current))))
        status.set("Comparison complete. Caller-selected order; no causal claim.")

    def output(suffix):
        value = dialogs.asksaveasfilename(parent=root, defaultextension=suffix,
                                          filetypes=[("Studio output", "*" + suffix)])
        return Path(value) if value else None

    def export_dashboard():
        source = selection(current)
        path = output(".html")
        if path is not None:
            save_dashboard(source, path)
            status.set("Verified HTML saved. Open the new file in your browser.")

    def export_diff():
        a, b = selection(baseline), selection(current)
        path = output(".html")
        if path is not None:
            save_comparison(a, b, path)
            status.set("Verified comparison saved. Open the new file in your browser.")

    def export_markdown():
        source = selection(current)
        path = output(".md")
        if path is not None:
            save_new(path, inspect_collection(source))
            status.set("Verified summary saved. Review before sharing.")

    def history_panel():
        from .desktop_history import build_history_window

        def assign(role, path):
            variable = baseline if role == "baseline" else current
            variable.set(str(path))
            show("Verified snapshot selected. Inspect or compare to refresh this preview.")
            status.set(f"History snapshot selected as {role}.")

        build_history_window(root, tk, ttk, dialogs, messages,
                             lambda: selection(current), assign, initial_history=demo_history)

    def demo_workspace():
        nonlocal demo_history
        from .desktop_workspace import create_demo_workspace, WORKSPACE_NAME, DISCLOSURE
        parent = dialogs.askdirectory(parent=root, mustexist=True,
                                      title="Choose parent folder for new demo workspace")
        if not parent:
            return
        history, a, b = create_demo_workspace(Path(parent) / WORKSPACE_NAME)
        demo_history = history
        baseline.set(str(a))
        current.set(str(b))
        show(DISCLOSURE + "\n" + markdown(compare(a, b)))
        status.set("Demo workspace created. Authored error is intentional, not a live regression.")

    buttons = (
        ("Inspect baseline", lambda: inspect(baseline)),
        ("Inspect current", lambda: inspect(current)),
        ("Compare", compare_selected),
        ("Save dashboard", export_dashboard),
        ("Save comparison", export_diff),
        ("Save summary", export_markdown),
        ("Snapshot history", history_panel),
        ("Create demo workspace", demo_workspace),
    )
    for i, (label, action) in enumerate(buttons):
        ttk.Button(actions, text=label, command=lambda a=action: guarded(a)).grid(
            row=i // 3, column=i % 3, sticky="ew", padx=3, pady=3)
    show("New here? Choose Create demo workspace to explore the bundled examples.\n\n"
         "Select a collection containing manifest.json, dashboard.html and the recorded reports.\n\n"
         "Use Inspect to verify and review. Select two same-scope collections to compare.\n"
         "Saved HTML and Markdown files must be new. No live tests are run.")
    return {"baseline": baseline, "current": current, "preview": preview, "status": status}


def main(argv=None):
    argparse.ArgumentParser(description=__doc__).parse_args(argv)
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
    except ImportError:
        print("Desktop interface requires Python with Tk support. Offline CLI remains available.", file=sys.stderr)
        return 2
    try:
        root = tk.Tk()
    except tk.TclError:
        print("Desktop display unavailable. Use offline CLI tools instead.", file=sys.stderr)
        return 2
    build_window(root, tk, ttk, filedialog, messagebox)
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
