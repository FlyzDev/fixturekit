# Optional DeepDiff evaluation

This small synthetic experiment compares projected fixture snapshots using
[DeepDiff](https://github.com/qlustered/deepdiff). It is not a released
FixtureKit command, an arbitrary-input diff service or a security guarantee.

Python 3.11+ is required by DeepDiff; tested on Python 3.13.

    python -m pip install -r examples/diff/requirements.txt
    python -m unittest discover -s examples/diff -v

The reusable example adapter in `compare.py` returns aggregate counts for
six known difference categories, not paths or values.
It detects same-type measurement changes as well as type changes, additions,
removals and ordered-array differences. Integer/float differences count as
type changes. A comparison hitting the engine's diff/pass limits is rejected,
not treated as a complete result. Before invoking DeepDiff, the adapter validates both in-memory snapshots:
exact JSON types only, string keys, finite floats, integers of at most 64
bits in magnitude, maximum depth 32, at most 10,000 nodes (including keys),
16,384 characters per string and 256 KiB aggregate UTF-8 string/key bytes
per snapshot. Cycles fail the depth bound; unknown result categories fail
closed. The difference budget must be an integer between 1 and 10,000.
These are input and result guards, not memory or time isolation.
Do not use this example on arbitrary or private captures: upstream diagnostic
behavior and resource limits need further review. Validation applies to
already-parsed objects; no untrusted JSON file loader or concurrent mutation
support is provided. Shape-only comparisons,
semantic changes and actual parser compatibility are distinct questions.

DeepDiff 9.2.1, cachebox 6.2.11 and orderly-set 5.5.0 are installed packages,
not vendored code. MIT license files were inspected; cachebox also ships
third-party license notices. A redistribution audit remains necessary before
bundling. The FixtureKit core retains its existing zero runtime dependencies.

See the [Cosa parser comparison pilot](cosa/README.md) for twelve actual
consumer cases distinguishing structural drift, parser acceptance and
projection-policy acceptance.

The [python-kasa energy comparison pilot](kasa/README.md) demonstrates
representation changes that preserve normalized measurements, and distinguishes
invalid getter output from projection-policy rejection.
