# Binned extrema: missing values are a declared policy

For an integer-coordinate 1D or 2D grid, a finite minimum can look plausible while
silently excluding a missing measurement. An approved plan fixes the edges,
point/value roster and whether missing measurements propagate or are omitted.
The receipt calculates each bin independently, preserves count and finite count,
and compares both extrema in explicit bin order. Empty and all-missing bins
both have null extrema but retain distinct counts. Interior bins are half-open,
the final edge is closed, and out-of-range records are counted separately.
This is deliberately restricted to integer coordinates/values, not a general
floating-point histogram oracle.

`python -S -B bin_extrema_receipt.py plan.json actual.json --plan-sha256 SHA256`
exits 0 for a match, 1 for disagreement, 2 for invalid evidence.
The plan is an object with `edges` (one/two arrays), `points` (rows),
`values` (integer/null) and `missing` (propagate/omit). The actual is an
ordered list with `bin` (zero-based index array), `min`, `max`.
No external services or data are needed.

## Native experiments

The motivation is [SciPy #27532](https://github.com/scipy/scipy/issues/27532).
Run `python bin_extrema_native.py` with NumPy 2.3.5 and SciPy 1.17.0 or 1.18.1.
Each version executes 144 native pairs of min/max calls:
2 dimensions × 3 missing patterns × 2 row orders × 3 integer offsets ×
2 statistic selectors × 2 missing policies. Under propagation 24 of 72
pairs incorrectly return a finite minimum in a mixed bin; every maximum
matches. Explicit omission (filtering missing source values) matches all 72
controls. The experiment is on invented data; it does not claim a fix to SciPy
or cover floating-point edges, infinities, or weighted statistics.
