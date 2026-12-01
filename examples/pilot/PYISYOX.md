# PyISYox post-redaction pilot (development source)

The opt-in `pyisyox` profile checks the exact JSON key `ssl` throughout
a parsed response. The upstream log redactor treats this whole field as
sensitive. Null, empty strings and explicit placeholders are accepted;
other values produce a structural finding. Generic audit rules remain
active. This does not decode nested serialized responses inside HAR
strings, inspect every ISY identifier, or replace the upstream scrubber.

Install the development source in a disposable virtual environment:

    python -m pip install .
    iot-fixture-audit --profile pyisyox examples/pilot/pyisyox-style-response.json

The sample is synthetic and not a real device capture. This profile is
not in the published alpha 3.

## First-party compatibility evidence

The actual `redact_sensitive` function from
[PyISYox commit 30b876ced6ddb0a765b04756391eec0f04437b3a](https://github.com/shbatm/pyisyox/blob/30b876ced6ddb0a765b04756391eec0f04437b3a/pyisyox/redactor.py)
was loaded from the pinned local checkout and exercised only on synthetic
data. Generic auditing detected the token field but not the synthetic
unmasked SSL container. The new profile detected both. After the
upstream redactor ran, the candidate passed, the input stayed unchanged
and the numeric state was preserved. Reinsertion of the synthetic SSL
container was detected.

This is not an upstream endorsement, full upstream test run or an
independent security review. Keep manual privacy review.
