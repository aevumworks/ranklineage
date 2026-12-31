# Covariance: count the labels actually shared by both series and weights

An independently approved row roster matters for labeled statistical
calculations. [xarray #12232](https://github.com/pydata/xarray/issues/12232)
describes covariance using an inconsistent degree-of-freedom count when
weights omit some coordinates.

We used six invented coordinate rosters (overlapping, reordered, extra
and missing labels), three positive integer weight patterns, two ddof
values, and implicit versus explicit inner alignment. Of 72 actual local
xarray 2026.12.0 calls, 12 of 18 implicit ddof=1 calls differ from the
exact shared-label reference. Other three groups (18 each) match.
NumPy 2.3.5 and pandas 3.1.2 were used. Explicit alignment of all three
inputs before calling covariance gives the expected control.

This receipt implements one declared convention: weighted central
covariance multiplied by n/(n-ddof), where n counts shared coordinate
labels. It is **not** a generally unbiased estimator for all weight
interpretations. It supports unique string labels, integer data and
strictly positive integer weights. No missing cell values, zero or
negative weights, multivariate axes or sampling-design claims.

Example plan:
```json
{"x":[["A",4],["B",6],["C",8]],"y":[["A",1],["B",4],["C",8]],"weights":[["A",1],["B",1]],"ddof":1}
```

```sh
python -S -B labeled_covariance_receipt.py plan.json 3 --require-plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_labeled_covariance_receipt
# Optional native comparison after installing the pinned dependencies:
python -B labeled_covariance_replay.py
```

The receipt reports approved shared labels, exact expected fraction,
and observed scalar agreement (relative/absolute tolerance 1e-12).
Scalar agreement alone does not prove the producer used those labels;
the roster is derived from the approved plan, not inferred from output.
Exit 0 match, 1 discrepancy, 2 unavailable.
