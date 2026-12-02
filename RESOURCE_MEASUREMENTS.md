# Representative synthetic resource measurements

First-party baseline measured on 2026-12-02 on an Apple Silicon Mac mini.
Source: core at 7808592 (no runtime code changes in this checkpoint).
These measurements are descriptive, not maximum resource guarantees or
cross-platform performance claims.

## Reproduce

From a trusted source checkout on macOS or Linux:

    python3 scripts/measure_resources.py

The script runs fixed synthetic workloads in fresh subprocesses, three
samples per size and workload. Each child has a 30-second timeout.
Projection measures JSON reading, projection, serialization and an output
count verification. JSON audit includes file parsing. Text audit includes
reading a synthetic log. Input construction and import time are excluded
from wall and CPU measurements. Peak RSS includes interpreter, imports,
fixture construction and operation; it is not incremental allocation.
macOS ru_maxrss is converted from bytes, Linux from KiB. Tables give
medians, not worst cases. No network or private diagnostics are involved.

## Python 3.9.6 (Darwin arm64)

| Workload | Records/lines | Input bytes | Wall ms | CPU ms | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| project | 100 | 7801 | 1.226 | 1.225 | 15.25 |
| project | 1000 | 78001 | 10.017 | 10.007 | 16.02 |
| project | 10000 | 780001 | 97.748 | 95.978 | 26.09 |
| audit | 100 | 7801 | 2.887 | 2.887 | 15.19 |
| audit | 1000 | 78001 | 26.423 | 26.394 | 15.78 |
| audit | 10000 | 780001 | 269.596 | 268.304 | 23.03 |
| audit-text | 100 | 2900 | 0.404 | 0.403 | 15.11 |
| audit-text | 1000 | 29000 | 3.823 | 3.816 | 15.20 |
| audit-text | 10000 | 290000 | 37.110 | 36.976 | 16.41 |

## Python 3.12.14 (Darwin arm64)

| Workload | Records/lines | Input bytes | Wall ms | CPU ms | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| project | 100 | 7801 | 0.802 | 0.801 | 22.45 |
| project | 1000 | 78001 | 6.449 | 6.430 | 23.25 |
| project | 10000 | 780001 | 63.388 | 62.844 | 32.08 |
| audit | 100 | 7801 | 2.330 | 2.212 | 22.31 |
| audit | 1000 | 78001 | 26.599 | 22.504 | 22.92 |
| audit | 10000 | 780001 | 200.426 | 196.094 | 29.41 |
| audit-text | 100 | 2900 | 0.350 | 0.350 | 22.16 |
| audit-text | 1000 | 29000 | 3.026 | 3.025 | 22.30 |
| audit-text | 10000 | 290000 | 30.536 | 29.936 | 23.56 |

## Interpretation and limits

These fixed workloads show roughly proportional wall time over the tested
range. JSON audit costs more than projection in this sample. The maximum
JSON input tested here is 780,001 bytes, below the 8 MiB CLI limit.
Different input structure, regex patterns, selected values, host load or
Python builds can produce different results. No adversarial worst-case
benchmark, OS-level resource enforcement, or independent review was
performed. The resource review gate remains partial.

Cross-entry-point regressions separately verify that files one byte over
the 8 MiB limit return CLI exit 2 and pytest failure without reporting
the input filename; projection emits no fixture and Tuya writes no
candidate. Mixed audit runs retain per-file results and error precedence.
Invalid placeholder policy stops file processing. These are behavioral
checks, not measurements of the rejected workload.

## Aggregate audit text budget follow-up

The current source introduces an aggregate 8,388,608-character JSON audit
budget, counting each key and string value occurrence. Strings are charged
and checked for valid UTF-8 before profile-specific processing of their
containing object or lexical scanning. This is not a byte/CPU/memory
guarantee or a change to the existing 8 MiB CLI input limit.

Repeated representative measurements on the same Mac mini, Python
3.12.14: at 10,000 JSON records, audit median wall time 199.552 ms,
CPU time 197.258 ms and peak RSS 29.39 MiB. Earlier baseline was
200.426 ms, 196.094 ms and 29.41 MiB respectively. No material regression
is apparent in this sample; this is not a statistical performance claim.
Five regression tests cover aggregate boundaries, keys, repeated
references, root strings and rejection before scanning oversized containers.

## Studio collection verification boundary

Single-process observations on macOS ARM64, system Python 3.9:
the recorded 47-check collection verified in 5.918 ms with 12.62 MiB peak
RSS; a 1 GiB logical-size sparse manifest was rejected (exit 2) in
5.621 ms with 12.52 MiB peak RSS. The size check rejects the file before
reading its contents. Timings include command function execution and
not interpreter startup. These are individual observations, not
statistical benchmarks or worst-case resource guarantees.

## JSON parsing preflight (unreleased source, checkpoint 153)

Single process per observation, macOS ARM64 system Python 3.9.6;
monotonic read/parse elapsed and process peak RSS, not a benchmark
distribution or worst-case guarantee. Previous code loaded from
c5f1b41; changed source used for after.

| Synthetic JSON | Before | After |
| --- | --- | --- |
| 1,000,001 empty objects in array (~3 MB) | accepted, 0.1028 s, 88.30 MiB | rejected, 0.3961 s, 16.22 MiB |
| 10,000 objects with boolean field | accepted, 0.0031 s, 13.58 MiB | accepted, 0.0179 s, 13.08 MiB |

The lexical budget trades CPU overhead for bounded structure before
the parser builds the tree. File and decoded string allocations
remain; no complete memory/CPU bound is claimed.

## Streaming lexical audit (checkpoint 154, unreleased)

Single-process observations on macOS ARM64 Python 3.9.6, with the
same synthetic input and unchanged lexical patterns. Before is
e58c04a. Times cover audit_text, process peak RSS includes interpreter
and input allocation.

| Input | Before time / peak RSS | After time / peak RSS |
| --- | --- | --- |
| 2,000,000 short clean lines followed by one synthetic email | 4.0842 s / 160.42 MiB | 0.8140 s / 18.25 MiB |
| 4,000,000 blank lines | 7.6062 s / 49.83 MiB | 0.0060 s / 16.36 MiB |
| 10,000 temperature lines | 0.0228 s / 14.31 MiB | 0.0003 s / 12.86 MiB |
| 1,800,000-character markerless line | 0.1665 s / 15.22 MiB | 0.0041 s / 14.22 MiB |

The dense case retained the exact email finding at line 2,000,001.
These are sampled observations, not worst-case regex or CPU bounds.

## JSON audit traversal (checkpoint 155, unreleased)

Single-process observations, macOS ARM64 system Python 3.9.6,
previous revision 99ed7a4 versus current source. Timings cover
audit_json; peak RSS includes the input and interpreter.

| Synthetic input | Before time / peak RSS | After time / peak RSS |
| --- | --- | --- |
| 199,999-item array including one synthetic email | 0.1511 s / 46.16 MiB | 0.1058 s / 15.88 MiB |
| 60 array wrappers around 199,901 items | 0.2695 s / 162.70 MiB | 0.1703 s / 15.69 MiB |
| 99,999-field object including one sensitive-field finding | 0.3040 s / 51.20 MiB | 0.2636 s / 28.69 MiB |
| 10,000 two-field sensor objects | 0.0663 s / 17.33 MiB | 0.0639 s / 15.11 MiB |

All four cases retained the same findings. The walker reserves pending
sibling counts without allocating a path tuple for every sibling.
The input tree itself is still resident. These are single-run
observations, not guaranteed resource bounds.

## Checkpoint 232: large enum policy

Single Mac mini Python 3.12.14 in-process synthetic observation:
10,000 short enum choices and 10,000 repetitions of the final choice.
Published Alpha 8: 3.1886 seconds; candidate: 0.0028 seconds.
Both returned identical data. Timing excludes input construction and
imports; this is not a general speedup, peak memory measurement, or
worst-case guarantee. Per-call membership sets trade additional memory
for avoiding repeated scans.

## Checkpoint 233: installed candidate comparison

Three fresh subprocesses per version and workload, Mac mini Python 3.12.14.
Both environments contain the installed wheel, no source imports.
Each input contains 10,000 repetitions of the final enum choice.
Median in-process projection time excludes construction and imports;
peak RSS includes interpreter, inputs and output. All outputs matched.

| Choices | Published time / peak RSS | Candidate time / peak RSS |
| ---: | --- | --- |
| 1 | 3.559 ms / 16.859 MiB | 2.009 ms / 16.938 MiB |
| 100 | 35.487 ms / 16.859 MiB | 2.095 ms / 16.891 MiB |
| 10000 | 3191.394 ms / 17.688 MiB | 2.674 ms / 18.125 MiB |

Descriptive same-host results, not general performance thresholds.
The largest case uses approximately 0.44 MiB additional peak RSS.
The candidate is not the published Alpha 8 artifact despite the same metadata version.
