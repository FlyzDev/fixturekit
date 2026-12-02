"""Create a new local demo workspace from verified bundled observations."""
from pathlib import Path

from .history import canonical
from .verify_collection import verify_with_reports

DOCS = Path(__file__).resolve().parents[2] / "docs"
WORKSPACE_NAME = "fixturekit-demo-workspace"
BASELINE = "historical-baseline"
CURRENT = "authored-current"
DISCLOSURE = (
    "Demonstration workspace, not a new test run.\n"
    "historical-baseline: recorded first-party synthetic CI observations.\n"
    "authored-current: intentionally modified input with an execution error "
    "and one mismatch. Not evidence of a real regression.\n"
    "Collections are integrity-checked, not provenance attestations.\n"
)


def create_demo_workspace(output, *, docs=None):
    docs = DOCS if docs is None else docs
    root = Path(output)
    prepared = {}
    for name, demo in ((BASELINE, "studio-demo"), (CURRENT, "studio-attention-demo")):
        result, reports = verify_with_reports(Path(docs) / demo)
        prepared[name] = canonical(result, reports)
    # Validate both inputs before creating anything. All outputs are exclusive.
    root.mkdir(exist_ok=False)
    history = root / "history"
    history.mkdir()
    for name, files in prepared.items():
        target = history / name
        target.mkdir()
        for filename, data in files.items():
            with (target / filename).open("xb") as handle:
                handle.write(data)
    with (root / "README.txt").open("x", encoding="utf-8", newline="\n") as handle:
        handle.write(DISCLOSURE)
    return history, history / BASELINE, history / CURRENT
