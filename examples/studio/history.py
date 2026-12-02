"""Store explicitly named, verified local Studio snapshots and compare them."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

from .collect_reports import build_collection
from .compare_collections import compare, markdown
from .comparison_view import render
from .verify_collection import verify_with_reports

MAX_SNAPSHOTS = 128
NAME = re.compile(r"[a-z0-9][a-z0-9_-]{0,47}", re.ASCII)
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
            *(f"lpt{i}" for i in range(1, 10))}


def name_check(name):
    if not NAME.fullmatch(name) or name in RESERVED:
        raise ValueError("invalid snapshot name")
    return name


def directory(path):
    path = Path(path)
    if path.is_symlink() or not path.is_dir():
        raise ValueError("expected trusted history directory")
    return path


def snapshot(root, name):
    return directory(directory(root) / name_check(name))


def canonical(result, reports):
    by_id = {r.get("consumer", r.get("scenario")): r for r in reports}
    paths = [Path(name + ".json") for name in by_id]
    files, manifest = build_collection(paths, result["scope"],
                                       reader=lambda p: by_id[p.stem])
    files["manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    return files


def entries(root):
    root = directory(root)
    names = []
    for path in root.iterdir():
        name_check(path.name)
        directory(path)
        names.append(path.name)
        if len(names) > MAX_SNAPSHOTS:
            raise ValueError("history limit exceeded")
    return sorted(names)


def describe(name, result, files):
    return {"name": name, "scope": result["scope"], "status": result["report_status"],
            "totals": result["totals"],
            "manifest_sha256": hashlib.sha256(files["manifest.json"]).hexdigest()}


def add(root, name, source):
    name_check(name)
    result, reports = verify_with_reports(source)
    files = canonical(result, reports)
    root = Path(root)
    root.mkdir(exist_ok=True)
    root = directory(root)
    if len(entries(root)) >= MAX_SNAPSHOTS:
        raise ValueError("history limit reached")
    target = root / name
    target.mkdir(exist_ok=False)
    # Write only canonical bytes reconstructed from the verified observations.
    # Manifest last; an interrupted import cannot appear complete.
    for filename, data in files.items():
        with (target / filename).open("xb") as handle:
            handle.write(data)
    return describe(name, result, files)


def list_snapshots(root):
    result = []
    for name in entries(root):
        verified, reports = verify_with_reports(snapshot(root, name))
        result.append(describe(name, verified, canonical(verified, reports)))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", required=True, type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    store = commands.add_parser("add")
    store.add_argument("name")
    store.add_argument("collection", type=Path)
    commands.add_parser("list")
    view = commands.add_parser("view")
    view.add_argument("--output", required=True, type=Path)
    browser = commands.add_parser("browse")
    browser.add_argument("--scope", required=True)
    browser.add_argument("--output-dir", required=True, type=Path)
    diff = commands.add_parser("compare")
    diff.add_argument("baseline")
    diff.add_argument("current")
    diff.add_argument("--format", choices=("markdown", "json", "html"), default="markdown")
    diff.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.command == "add":
            print(json.dumps(add(args.history, args.name, args.collection), indent=2))
        elif args.command == "list":
            print(json.dumps(list_snapshots(args.history), indent=2))
        elif args.command == "view":
            from .history_view import render as render_history
            text = render_history(list_snapshots(args.history))
            with args.output.open("xb") as f:
                f.write(text.encode("utf-8"))
        elif args.command == "browse":
            from .history_browser import build
            count, pairs = build(args.history, args.scope, args.output_dir)
            print(json.dumps({"snapshots": count, "comparisons": pairs}))
        else:
            result = compare(snapshot(args.history, args.baseline),
                             snapshot(args.history, args.current))
            text = (render(result) if args.format == "html" else
                    json.dumps(result, indent=2) + "\n" if args.format == "json" else markdown(result))
            if args.output is None:
                print(text, end="")
            else:
                with args.output.open("xb") as f:
                    f.write(text.encode("utf-8"))
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("History operation failed. Check snapshot names, collection integrity and output location.",
              file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
