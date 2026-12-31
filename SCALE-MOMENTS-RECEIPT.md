# Extreme-scale binary64 standardized moments

SciPy [#27490](https://github.com/scipy/scipy/issues/27490) and
[#27489](https://github.com/scipy/scipy/issues/27489) describe loss of
scale invariance in z-score, skewness and kurtosis. Here six small
nonconstant patterns are exactly rescaled by powers of two at seven
exponents, including magnitude extremes. Both SciPy 1.17.0 and 1.18.1
run on NumPy 2.3.5. Each version runs 42 cases, three metrics per case,
both native and an explicit rescaled control (504 metric evaluations).

Per version the default native calculations differ or are nonfinite:
z-score 20/42 (14 finite differences, 6 nonfinite), skew 24/42
(nonfinite), Fisher excess kurtosis 36/42 (nonfinite). Every rescaled
control matches the independent reference (126/126 per version).
These are actual synthetic CPU computations, not model evaluation data.

The reference converts each finite binary64 input to an exact rational,
computes population centered moments, and converts bounded ratios
only at the end. Z-score uses ddof=0; skew uses the biased/population
definition; kurtosis is biased/population Fisher excess. Constant
samples are undefined and refused, not assigned a fake number.
The scope is 2..4096 finite floats. It is a small verification oracle,
not a high-throughput statistical implementation or proof of all
possible SciPy parameters. The example rescaling uses known exact
powers of two for these synthetic cases; arbitrary inputs may need
additional careful treatment for lost precision.

```sh
python -S -B -m unittest test_scale_moments_receipt
python -B scale_moments_replay.py
```

The first command requires no external dependency. Native replay
requires the pinned SciPy/NumPy versions. Exact-rational reference
ratios and the 1e-12 absolute comparison threshold are independent of
SciPy's computations. A nonfinite result is not treated as matched.

## Check a saved computation without SciPy

`float.hex()` encodes the precise finite binary64 values as strings;
an approved plan holds the exact source vector and tolerance, while the
separate capture holds each observed z-score, skew and kurtosis.
An explicit null in a captured metric is unavailable/nonfinite, not a
match. The receipt reads both files without altering them, verifies the
independent plan SHA-256 and returns a digest of the observed result.
It does not imply that a captured file actually came from SciPy.

```sh
python -S -B -m scale_moments_receipt plan.json capture.json --plan-sha256 APPROVED_PLAN_HEX
```

Exit 0 means all three metrics match the approved source/tolerance,
1 means one or more metrics differ, and 2 means the evidence is
unavailable. A constant source remains undefined.

Try a no-install replay using committed actual SciPy 1.18.1 captures:

```sh
python -S -B try_scale_moments.py
```

The two actual native extreme-scale captures are rejected; their
rescaled counterparts pass; stale source pins are refused. All
inputs remain byte-identical. Native calibration can separately be
recreated with `python -B capture_scale_moments_demo.py OUTPUT_DIRECTORY`
using the pinned SciPy and NumPy versions.

## Exact integer reduction

All finite binary64 denominators are powers of two. Instead of reducing
each fraction throughout centering and moment computations, align each
number once to the largest denominator, center the aligned integer
numerators by multiplying each by n and subtracting their sum, and cancel
the common denominator in the final standardized ratios. This preserves
the exact mathematical oracle and float conversions. The original
per-value Fraction implementation remains the independent baseline used
in regression and performance measurements.

Actual local Linux x86_64/Python 3.12.16 measurement compared the prior
implementation from commit `1fdd14c69fc421f47d06e9ce80bf947c580db294`
with the aligned integer implementation. All metrics matched exactly as
`float.hex()` for 82 vectors and 24,742 inputs, including subnormals,
large mixed exponents, and very close values. Existing SciPy two-version
captures and demo receipts remain identical.

With 4,096 values, three repetitions per implementation (median wall
times; host contention not controlled):

| synthetic vector | prior Fraction | aligned integer | speedup |
|---|---:|---:|---:|
| ordinary | 0.13564 s | 0.02204 s | 6.15× |
| mixed exponents | 2.62352 s | 0.65710 s | 3.99× |
| subnormal | 0.19949 s | 0.00958 s | 20.83× |

See `scale-moments-integer-benchmark-observed.json`. To repeat with the
exact previous source file, obtain the prior commit's
`scale_moments_receipt.py` and pass its path to
`python -B benchmark_scale_moments.py OLD_SOURCE.py`; its SHA-256 is
checked before importing. Timings are recorded measurements, not CI floors.
