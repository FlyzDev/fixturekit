# Plugwise XML fixture pilot (development source)

The opt-in `plugwise` profile checks nine documented XML fields against
explicit placeholder values. It parses the XML rather than accepting a
placeholder substring. For example, a short_id must equal abcdefgh.
The example uses the values documented by the upstream project, not a
real capture. Matching local tag names in namespaces are also checked.

    python -m pip install .
    iot-fixture-audit --profile plugwise examples/pilot/plugwise-style-domain.xml

This is an XML-only profile, not a JSON profile. It accepts UTF-8 files
up to 8 MiB, rejects malformed XML and DTDs, and bounds XML element depth
and count. Generic text checks still run on the original XML. They do not
decode every XML entity or serialized payload; the structural check only
covers the selected elements. Attributes and other tags are not covered
by the structural rules. JSON placeholder policies do not apply.

The placeholder allowlist follows the upstream README and is intentionally
narrower than the upstream shell check. Different but legitimate scrubbed
values may be flagged. Upstream recommends preserving some MAC addresses
for identity; FixtureKit does not silently exempt them. Review existing
fixture semantics and do not modify identifiers indiscriminately.

## First-party compatibility evidence

Against pinned [python-plugwise bde0c9f5dc33489bdb269cd2c0b0254736f0de95](https://github.com/plugwise/python-plugwise/tree/bde0c9f5dc33489bdb269cd2c0b0254736f0de95),
the actual upstream scripts/pre-commit.sh was run in a disposable directory
containing only the synthetic XML sample. Both tools accepted the documented
placeholders. A synthetic suffix appended to short_id passed the upstream
line-oriented substring check but was rejected by the new structural check.
This is one narrow example, not a comparative scanner benchmark or a
complete compatibility claim. Keep upstream checks and manual review.
No upstream endorsement, independent QA or real device testing is claimed.
Not included in published alpha 3.
