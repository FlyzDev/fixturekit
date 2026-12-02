"""Fresh-build canonical Alpha 9 rehearsal, not a release pipeline.

Use a disposable exact-revision checkout and the released build lock.
The published reference is immutable. Only trusted build outputs are read.
"""
import argparse
import json
from pathlib import Path
import subprocess
import sys

from compare_alpha9_windows import require
from experiment_alpha9_canonical import canonical_source, canonical_wheel
from reproduce_alpha9 import (
    WHEEL, SDIST, WHEEL_SHA256, sha256, reproduce,
)

CANONICAL_SOURCE_SHA256 = "928c590740cce655f22428154666e120bebe9f48b024a24cbee2dc3bae6e02ca"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    source = args.source.resolve()
    # Existing rehearsal checks exact revision, clean checkout, reference
    # digests, build exit status, strict twine and distribution contracts.
    # Keep raw reproduction result, including any native byte mismatch.
    raw_exact = reproduce(source, args.reference, output)
    canonical = output / "normalized"
    canonical.mkdir()
    canonical_wheel(output / "dist" / WHEEL, canonical / WHEEL)
    canonical_source(output / "dist" / SDIST, canonical / SDIST)
    w = sha256((canonical / WHEEL).read_bytes())
    s = sha256((canonical / SDIST).read_bytes())
    require(w == WHEEL_SHA256, "normalized wheel differs from published hash")
    require(s == CANONICAL_SOURCE_SHA256, "normalized source differs from reviewed hash")
    subprocess.run([sys.executable, "-m", "twine", "check", "--strict",
                    str(canonical / WHEEL), str(canonical / SDIST)], check=True)
    subprocess.run([sys.executable, str(source / "scripts/check_distribution.py"),
                    str(canonical)], check=True)
    result = {"raw_reproduction_pass": raw_exact,
              "normalized_wheel_sha256": w, "normalized_source_sha256": s,
              "canonical_rehearsal_pass": True}
    with (output / "normalized-result.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()

