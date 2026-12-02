# Contributor workflow measurements — checkpoint 296

First-party local measurements on macOS ARM64, CPython 3.12.14,
exact public Tuya starter SHA-256
982e40f2203e492c4414cf55d66db450afdc2670d8f523f2e532ab5cb4e85666.
The hosted Linux, macOS and Windows matrix [46945051851](https://github.com/FlyzDev/fixturekit/actions/runs/46945051851)
passed 3/3; these are separate functional tests, not timing measurements.

| Operation | Observed time |
| --- | ---: |
| New Python venv including pip | 1.887 s |
| No-cache hash-checked PyPI installation | 0.997 s |
| README-equivalent manual extraction, median | 20.855 ms |
| FixtureKit helper, median | 33.644 ms |

30 paired fresh-process trials per method, alternating order, new output
directories. The baseline implements the upstream README extraction
with a caller-selected local output directory; it is not the entire
upstream test workflow. Both methods used the same interpreter and
small clean synthetic input. All 30 output pairs were semantically equal.
The helper adds a median 12.789 ms of elapsed process time in this sample.
On separate authored inputs, the manual extractor retained device_info
and wrote an unmasked media marker; the helper normalized the former
and rejected the latter before creating a file. Keep upstream tests.
The exact observed aggregate is in measurements/checkpoint-296.json.

Rehearse on a trusted local Python 3.12 environment, from the checkout:

    python scripts/measure_tuya_contributor.py docs/downloads/fixturekit-tuya-contributor-a9.zip new-measurement-directory

Requires network access for a fresh hash-pinned wheel install; no device
or real diagnostic is used. The script measures machine elapsed time,
not human effort, manual review time, download/extraction time, setup
friction or the complete upstream test suite. One host and one small
sample do not establish a general performance benchmark. The setup
script was adapted for a caller-selected output directory after the
recorded run. No maintainer time-savings or independent adoption claim.
