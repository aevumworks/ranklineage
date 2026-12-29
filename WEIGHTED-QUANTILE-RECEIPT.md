# Weighted inverted-CDF quantiles with infinite support

[SciPy #27486](https://github.com/scipy/scipy/issues/27486) reports that
a real positive infinity can be incorrectly dropped due to a
zero-weight placeholder, making a quantile depend on input order.

We tested actual SciPy 1.17.0 and 1.18.1 with NumPy 2.3.5: five
synthetic value/weight patterns, every ordering of each pattern,
six quantiles, four methods (4,896 quantile decisions across versions).
The independent reference uses exact integer cumulative mass with an
explicit rational probability. No interpolation involving infinities.

For **each version**, among 612 decisions per method:

| Method | Differed | NaN |
|---|---:|---:|
| Native weighted | 284 | 278 |
| Remove zero weights then native weighted | 294 | 294 |
| Expand integer weights then native unweighted | 294 | 294 |
| Direct rank from sorted expanded synthetic array | 0 | 0 |

In the issue's original three-pair pattern, three of six native
orderings give the wrong 70th percentile; filtering zero weights
repairs that specific quantile. But at the 100th percentile and other
infinite boundaries, native quantile can return NaN even after
filtering or expansion. The golden reference and direct rank both
retain legitimate infinities. This does not claim that all SciPy
quantile methods, weight types, or input shapes have this defect.

The standalone `weighted_quantile_receipt.reference` computes the
least value whose positive cumulative integer mass meets the specified
rational threshold; q=0 selects the minimum positive-weight value.
It uses sorted weighted support without expanding production data.
Only finite exact integers in ±2^53, explicit "+inf"/"-inf", and
nonnegative integer weights up to 2^31−1 are supported. All-zero
weights, NaN and unapproved types are refused. The probability is an
exact rational with denominator at most 10^9. It is a reference for
this explicit inverse-CDF definition, not a general interpolated
quantile replacement.

```sh
python -S -B -m unittest test_weighted_quantile_receipt
python -B weighted_quantile_replay.py
```

The first command uses only Python standard library. The second requires
the pinned SciPy and NumPy packages.

## Check independently captured values without installing SciPy

The approved plan contains literal `values`, `weights`, and an ordered
list of rational `probabilities` as numerator/denominator pairs.
The captured output is an ordered JSON list of exact integers,
explicit signed infinities, or null (an unavailable observation
that never matches). The plan SHA-256 is independently required,
and the returned receipt includes the captured bytes' SHA-256.

```sh
python -S -B -m weighted_quantile_receipt plan.json capture.json --plan-sha256 APPROVED_PLAN_HEX
```

Exit 0 means exact ordered decisions match, 1 means at least one
decision or count differs, and 2 means the evidence is unavailable.
The receipt does not prove that the captured results actually came
from a particular implementation.

To verify real SciPy 1.17.0 output examples without installing it:

```sh
python -S -B try_weighted_quantile.py
```

The native, reordered, filtered and expanded captures are rejected;
only the direct-rank capture matches every expected quantile. A
stale plan digest is refused. The original files remain unchanged.
The native capture fixture can separately be regenerated with
`python -B capture_weighted_quantile_demo.py OUTPUT_DIRECTORY`
using the pinned SciPy and NumPy versions.
