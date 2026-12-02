"""Local snapshot management panel for the experimental Studio desktop."""
from pathlib import Path

from .history import add, list_snapshots, snapshot
from .verify_collection import verify

ERRORS = (OSError, ValueError, TypeError, KeyError, RecursionError)


def open_history(root):
    """Return only verified rows, never an unchecked filesystem listing."""
    return list_snapshots(root)


def import_current(root, name, source):
    # Refuse to extend an invalid history.
    open_history(root)
    return add(root, name, source)


def select_snapshot(root, name):
    path = snapshot(root, name)
    verify(path)
    return path


def build_history_window(parent, tk, ttk, dialogs, messages, get_current, assign, *, initial_history=None):
    window = tk.Toplevel(parent)
    window.title("FixtureKit Studio · Snapshot history")
    window.geometry("760x480")
    window.minsize(480, 350)
    frame = ttk.Frame(window, padding=16)
    frame.pack(fill="both", expand=True)
    frame.columnconfigure(1, weight=1)
    frame.rowconfigure(2, weight=1)
    location = tk.StringVar(master=window)
    name = tk.StringVar(master=window)
    status = tk.StringVar(master=window, value="Choose a dedicated history directory.")
    ttk.Label(frame, text="Verified snapshot history", font=("TkDefaultFont", 16, "bold")).grid(
        row=0, column=0, columnspan=3, sticky="w", pady=(0, 12))
    ttk.Label(frame, text="History folder").grid(row=1, column=0, sticky="w")
    ttk.Entry(frame, textvariable=location, state="readonly").grid(row=1, column=1, sticky="ew", padx=8)
    table = ttk.Treeview(frame, columns=("scope", "status", "counts"), selectmode="browse")
    table.heading("#0", text="Snapshot")
    table.column("#0", width=160, minwidth=80)
    for key, label, width in (("scope", "Scope", 100), ("status", "Status", 80),
                              ("counts", "Passed / recorded", 130)):
        table.heading(key, text=label)
        table.column(key, width=width, minwidth=65)
    table.grid(row=2, column=0, columnspan=2, sticky="nsew", pady=12)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=table.yview)
    scroll.grid(row=2, column=2, sticky="ns", pady=12)
    table.configure(yscrollcommand=scroll.set)
    ttk.Label(frame, text="New snapshot name").grid(row=3, column=0, sticky="w")
    ttk.Entry(frame, textvariable=name).grid(row=3, column=1, sticky="ew", padx=8)

    def root():
        if not location.get():
            raise ValueError("no history selected")
        return Path(location.get())

    def clear():
        for item in table.get_children():
            table.delete(item)

    def refresh():
        clear()
        rows = open_history(root())
        for row in rows:
            count = row["totals"]
            table.insert("", "end", iid=row["name"], text=row["name"],
                         values=(row["scope"], row["status"].upper(),
                                 f'{count["passed"]}/{count["tests"]}'))
        status.set(f"{len(rows)} verified snapshots. Names are not execution dates.")

    def guarded(action):
        try:
            action()
        except ERRORS:
            status.set("Operation failed. Check history integrity, snapshot name and selection.")
            messages.showerror("Studio history", status.get(), parent=window)

    def browse():
        value = dialogs.askdirectory(parent=window, mustexist=True)
        if value:
            location.set(value)
            refresh()

    def save():
        import_current(root(), name.get(), get_current())
        name.set("")
        refresh()
        status.set("Current collection saved. Existing snapshots preserved.")

    def use(role):
        selected = table.selection()
        if len(selected) != 1:
            raise ValueError("choose one snapshot")
        path = select_snapshot(root(), selected[0])
        assign(role, path)
        status.set(f"Verified snapshot selected as {role}.")

    ttk.Button(frame, text="Browse…", command=lambda: guarded(browse)).grid(row=1, column=2)
    ttk.Button(frame, text="Save current", command=lambda: guarded(save)).grid(row=3, column=2)
    actions = ttk.Frame(frame)
    actions.grid(row=4, column=0, columnspan=3, sticky="ew", pady=12)
    for i, (label, action) in enumerate((
        ("Refresh", refresh),
        ("Use as baseline", lambda: use("baseline")),
        ("Use as current", lambda: use("current")),
    )):
        actions.columnconfigure(i, weight=1)
        ttk.Button(actions, text=label, command=lambda a=action: guarded(a)).grid(
            row=0, column=i, sticky="ew", padx=3)
    ttk.Label(frame, textvariable=status, wraplength=440).grid(
        row=5, column=0, columnspan=3, sticky="w")
    if initial_history is not None:
        location.set(str(initial_history))
        guarded(refresh)
    return {"window": window, "location": location, "name": name, "table": table, "status": status}
