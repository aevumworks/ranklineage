# Independent Mann–Whitney U and degenerate-tie receipt

A real precision error can turn two identical constant samples into a
statistically significant difference. [SciPy #27472](https://github.com/scipy/scipy/issues/27472)
reports this for float32. Our independent replay uses exactly representable
integer observations, three patterns (constant, balanced ties, unequal ties),
nine sample-size pairs, two permutations, two dtypes and two installed SciPy
versions (1.17.0 and 1.18.1, NumPy 2.3.5): 216 measured calls.

For each version, 24 of 54 float32 calls have an incorrect U, 6 of the
nondegenerate float32 cases have p-values outside the recorded tolerance
(relative 1e-5 or absolute 1e-7), and 2 all-tie cases spuriously return
p < 0.05. All 54 float64 U values and all 34 nondegenerate float64
p-values match in each version. On the reported two 11,587-zero samples,
float32 produces U=67,129,272 and p=0, instead of exact U=67,129,284.5.
Float64 gives p=1 in 1.17.0 and NaN in 1.18.1 for that case.
We record these conventions separately; the reference marks zero variance
undefined instead of endorsing a significance conclusion.

`reference(x,y)` independently counts pairwise wins and half ties by
frequency, returns exact doubled U and exact rational tie variance, and
computes the two-sided asymptotic normal approximation with continuity
correction only if variance is positive. It is dependency-free and
requires bounded integer observations, not arbitrary float data.
It is not an exact/permutation significance test, a test of sampling
assumptions, or an assurance of accuracy for extreme normal-tail values.

```sh
python -S -B -m unittest test_mannwhitney_receipt
python -m pip install numpy==2.3.5 scipy==1.18.1
python -B mannwhitney_replay.py --full
```

The recorded compact reports retain totals and the exact issue example.
The full replay exposes every individual comparison. Unit tests
independently enumerate 1,521 small pairings via direct pair counting,
including tie cases, swap invariance and input permutation invariance.

## Verify stored results without scientific packages

An independently approved compact frequency plan represents the two
samples as unique integer/count pairs (each sample at most 200,000
observations); e.g. `{"x":[[0,11587]],"y":[[0,11587]]}`.
The verifier computes the exact doubled U and tie variance directly
from counts, without expanding repeated observations. Bind a captured
result to the plan by its SHA-256. Its JSON fields are
`plan_sha256`, exact integer `twice_u`, and `pvalue_hex`
(canonical Python binary64 `float.hex()`, or null for undefined).

```sh
python -S -B mannwhitney_receipt.py approved.json observed.json --require-approved-sha256 APPROVED_SHA256
python -B mannwhitney_cli_replay.py
```

0 means numerical agreement under the declared policy; 1 mismatch;
2 invalid/unavailable evidence. For zero variance this policy accepts
only null, even if a library convention returns 1. The numerical
tolerance for nondegenerate p (relative 1e-5 or absolute 1e-7) is not
a guarantee of the same decision near a scientific threshold.
The verifier neither authenticates the producer nor validates the
sampling design. Both inputs are read only. The native replay saves
three actual SciPy cases in float32 and float64 plus independent
references, checks them in a stdlib-only subprocess, and tests stale
pins for every observation (18 results and 18 refusals across versions).
