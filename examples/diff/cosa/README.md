# Cosa parser comparison pilot

This optional experiment uses the actual Cosa read-only endpoint parser,
the consumer's synthetic fixture and its existing projection policy.
No HTTP requests, real devices, credentials or production configuration
are involved. The parser is unmodified.

The comparison deliberately separates three observations: DeepDiff category
counts, parser acceptance, and FixtureKit projection-policy acceptance.

| Synthetic mutation | Diff category | Parser | Projection |
| --- | --- | --- | --- |
| Temperature 21.2 to 22.2 | Value change | Accept | Accept |
| Humidity 45 to 45.0 | Type change | Accept | Accept |
| Temperature to string | Type change | Reject | Reject |
| Temperature to boolean | Type change | Reject | Reject |
| Remove temperature | Removed field | Reject | Reject |
| Remove humidity | Removed field | Accept | Reject |
| Humidity to null | Type change | Accept | Reject |
| Unrecognized string mode | Value change | Accept | Reject |
| Mode to integer | Type change | Reject | Reject |
| Different endpoint ID | Value change | Reject | Reject |
| Temperature outside fixture bounds | Value change | Accept | Reject |
| Add unknown field | Added field | Accept | Omit field |

These are observed behaviors for one pinned consumer and policy, not
a general compatibility score. For example, an integer-to-float change
is harmless here, whereas a changed endpoint identity is rejected even
without a type change. A stricter fixture policy does not establish a
parser defect, and parser acceptance does not establish safe device
behavior. No physical writes are tested.

## Reproduce

Use a disposable environment with Python 3.13 and Git. From the
FixtureKit checkout, clone the public consumer into a new directory:

    git clone https://github.com/FlyzDev/cosa-ha.git cosa-comparison-upstream
    git -C cosa-comparison-upstream checkout --detach 31f009a26f9fb556cd7de8e6a3b1716c8e1334a3

Check the exact revision before running. Install the optional dependencies
in the disposable environment:

    python -m pip install -r examples/diff/requirements.txt homeassistant==2025.12.5

On a POSIX shell, run from the FixtureKit repository root:

    PYTHONPATH="$PWD:$PWD/cosa-comparison-upstream" python -m unittest discover -s examples/diff/cosa -v

The local pilot was verified using the existing Python 3.14.7 lab
environment with Home Assistant 2026.9.0, DeepDiff 9.2.1 and released
FixtureKit 0.1.0a6. The hosted workflow targets Python 3.13 and the
consumer's replay Home Assistant version; hosted verification is separate.
The consumer source is not vendored. Cosa is Apache-2.0.
