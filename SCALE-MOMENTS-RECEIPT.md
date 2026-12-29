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
