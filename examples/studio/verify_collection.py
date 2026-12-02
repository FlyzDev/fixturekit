"""Check a recorded Studio collection offline without writing or executing tests."""
import argparse
import json
from pathlib import Path
import sys

from .collect_reports import SCOPES, build_collection
from .render_report import MAX_BYTES, unique_pairs, read_bounded_file, parse_report


def verify_with_reports(directory):
    root = Path(directory)
    raw = read_bounded_file(root / "manifest.json", MAX_BYTES)
    supplied = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_pairs)
    if type(supplied) is not dict or type(supplied.get("scope")) is not str or supplied["scope"] not in SCOPES:
        raise ValueError("unknown collection scope")
    scope = supplied["scope"]
    # Only catalog-derived filenames are accessed, never manifest paths.
    paths = [root / (identity + ".json") for identity in SCOPES[scope]]
    observed = {}

    def reader(path):
        raw = read_bounded_file(path, MAX_BYTES)
        observed[path.name] = raw
        return parse_report(raw)

    files, manifest = build_collection(paths, scope, reader=reader)
    expected = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    if raw != expected:
        raise ValueError("manifest differs from canonical collection")
    for name, data in files.items():
        actual = observed[name] if name in observed else read_bounded_file(root / name, len(data))
        if actual != data:
            raise ValueError("collection bytes differ")
    result = {"integrity": "pass", "scope": scope, "report_status": manifest["status"],
              "totals": manifest["totals"], "files_verified": len(files)}
    # Use the same verified bytes, not a second filesystem read.
    return result, [parse_report(observed[path.name]) for path in paths]


def verify(directory):
    return verify_with_reports(directory)[0]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args(argv)
    try:
        result = verify(args.directory)
    except (OSError, ValueError, TypeError, KeyError, RecursionError):
        print("Collection verification failed. Check the files and viewer revision.", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
