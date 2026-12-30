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

## Two-sided decisions must not depend on swapping the groups

A separate nondegenerate binary-sample study tests the centering
boundary after rank accumulation. The four equal-size fixtures use
counts of ones (795,726), (507,450), (228,189), (1668,1581) for group
sizes 4105, 4113, 4119, 4127; each also has two nearby count controls,
both input orders, and both group orientations.

In the first case, exact doubled U for X is 17,134,270 and the exact
null mean of U is 8,425,512.5. Both U values are representable in
float32 but the half-integer null mean is not. The reference two-sided
p is approximately 0.050000322179 in either orientation. The actual
float32 result on SciPy 1.17.0 and 1.18.1 was 0.0499995463 versus
0.0500011630 after swapping groups. Float64 agreed with the reference.

A total of 384 native calls (96 per route) compare two installed
releases and two exact source-module replays. The latter execute
only the pinned `_mannwhitneyu.py` against SciPy 1.18.1 dependencies;
they are **not** complete builds of main or the PR branch.

| Runtime or source module | float32 exact U (of 48) | float32 decisions differ from reference (of 48) | group swaps disagree (of 24) |
|---|---:|---:|---:|
| SciPy 1.17.0 | 26 | 6 | 2 |
| SciPy 1.18.1 | 26 | 6 | 2 |
| Pinned main module | 48 | 8 | 8 |
| Pinned #27474 module | 48 | 8 | 8 |

All float64 results matched the existing numerical and decision
receipts. The main module at
[e60a365](https://github.com/scipy/scipy/blob/e60a36516b154f162fb3c3b0a14e210a37535ada/scipy/stats/_mannwhitneyu.py)
and the [#27474 candidate](https://github.com/scipy/scipy/pull/27474)
module both preserved all U values in this fixture, but the separate
centering discrepancy remained. This supports investigating the
centering step; it is not a general upstream correction or a
recommendation about statistical inference.

The existing frequency-plan receipt accepts an **optional** extra
member for an independently approved decision policy:
```json
{"decision":{"threshold":"0.05","guard_band":"0.000000000001"}}
```
Add it alongside `x` and `y` before pinning the plan. The rule compares
captured p strictly below the threshold versus not below. The caller
sets a positive guard band for the approximate reference: within that
band, or when variance is undefined, the reference is indeterminate
and the receipt cannot match. A numerical p-value within tolerance
does not pass when its threshold decision changes. The guard band
is not a certified numerical error bound or sampling confidence
interval. Without this optional member, the original numerical
receipt is unchanged.

```sh
python -S -B -m unittest test_mannwhitney_receipt
python -B mannwhitney_swap_replay.py
```

For the separately pinned source-module checks, install SciPy 1.18.1
and NumPy 2.3.5. Fetch the two exact modules (the replay validates
their SHA-256) and run them on this release runtime:

```sh
curl -fsSL https://raw.githubusercontent.com/scipy/scipy/e60a36516b154f162fb3c3b0a14e210a37535ada/scipy/stats/_mannwhitneyu.py -o main.py
curl -fsSL https://raw.githubusercontent.com/RedShiftedLabs/scipy/9917d463748d69fa55e25c6f1487cdfdf7c8a7a9/scipy/stats/_mannwhitneyu.py -o pr.py
python -B mannwhitney_swap_replay.py --route main --source main.py
python -B mannwhitney_swap_replay.py --route pr --source pr.py
```

The native release CI replays both installed versions; documented
source-module observations are included separately. No real study
data, claim of significance, or statistical decision advice is involved.

## Equal-size binary ties: conditional inference is a separate method

[SciPy #26115](https://github.com/scipy/scipy/issues/26115) discusses
numerical evidence before changing auto-selection. For a fixed pooled
histogram and exchangeable labels, the binary equal-sized case needs
only a hypergeometric count, not random permutations or a generic
rank-distribution implementation.

The fictional 100-vs-100 float64 fixture has 57 ones in X and 43 in Y
(the rest zeros). U is 5700. Independent integer enumeration counts
the inclusive centered two-sided tail over all C(200,100) assignments.
The conditional p-value is 0.065726441965837. SciPy 1.17.0 (NumPy
2.3.5) produced:

| Method | p-value | Reject at 0.05 |
| --- | ---: | --- |
| Conditional exact count | 0.06572644 | No |
| Auto | 0.04843494 | Yes |
| Asymptotic, continuity corrected | 0.04843494 | Yes |
| SciPy exact (untied reference distribution) | 0.08744212 | No |
| 99,999 permutations, seed 42 | 0.06488 | No |

The exact count agrees with SciPy's independent hypergeometric CDF
and direct index-level enumeration of every small binary allocation
in unit tests. This is an inference-method difference, not the
float32 defect discussed above. The bounded helper accepts n <= 1024,
equal-size binary counts only. No unequal-size convention, general
continuous-data performance, sampling validity, or auto-default
change is claimed. R was not available in this environment.

```sh
python -S -B -m unittest test_mannwhitney_receipt.BinaryConditionalTests
python -B mannwhitney_binary_replay.py
```

Follow-up: local SciPy 1.18.1 gives the same four binary-test p-values
as 1.17.0. Separately, hosted CI
[run 52723804459](https://github.com/aevumworks/ranklineage/actions/runs/52723804459)
observed the existing float32 swap example p-values shift by
2.61e-8 relative to the local 1.18.1 capture; every categorical count
and threshold decision was identical. Both independently recorded
1.18.1 reports are retained; the comparison keeps the original
per-report tolerance (1e-8 for float32) and exact counts/decisions,
rather than widening a tolerance or replacing the older report.
A new numerical profile remains a mismatch.
