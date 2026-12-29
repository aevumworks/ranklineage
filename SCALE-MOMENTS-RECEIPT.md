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
