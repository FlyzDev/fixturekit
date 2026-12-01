# Optional DeepDiff evaluation

This small synthetic experiment compares projected fixture snapshots using
[DeepDiff](https://github.com/qlustered/deepdiff). It is not a released
FixtureKit command, an arbitrary-input diff service or a security guarantee.

Python 3.11+ is required by DeepDiff; tested on Python 3.13.

    python -m pip install -r examples/diff/requirements.txt
    python -m unittest discover -s examples/diff -v

The example returns aggregate category counts, not paths or values.
It detects same-type measurement changes as well as type changes, additions,
removals and ordered-array differences. Integer/float differences count as
type changes. A comparison hitting the engine's diff/pass limits is rejected,
not treated as a complete result. The limits are not memory or time isolation.
Do not use this example on arbitrary or private captures: upstream diagnostic
behavior and resource limits need further review. Shape-only comparisons,
semantic changes and actual parser compatibility are distinct questions.

DeepDiff 9.2.1, cachebox 6.2.11 and orderly-set 5.5.0 are installed packages,
not vendored code. MIT license files were inspected; cachebox also ships
third-party license notices. A redistribution audit remains necessary before
bundling. The FixtureKit core retains its existing zero runtime dependencies.
