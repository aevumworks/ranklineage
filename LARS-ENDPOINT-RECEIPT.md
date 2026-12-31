# Full least-angle regression endpoint acceptance

[scikit-learn #35913](https://github.com/scikit-learn/scikit-learn/issues/35913)
reports a full-path LARS coefficient discrepancy. It is explicitly not
ready for an upstream PR and the reporter has a proposed fix. This is an
independent synthetic-data result check, not a proposed upstream patch.

The experiment uses 24 seeded, full-column-rank 30x8 normal matrices,
two feature-scale settings and intercept on/off. The control is the
same design (including a column of ones for the intercept) evaluated
with NumPy least squares. For each of the 96 designs we run both
`Lars()` at its default path budget and `LinearRegression()`.

On both scikit-learn 1.8.0 and 1.9.1 (192 actual fits per version),
two scaled Lars endpoints (seed 13, intercept on/off) differ from
the independent least-squares training predictions and have nonzero
normal-equation residuals. No warnings occurred for those two fits.
All 96 LinearRegression controls and 94 remaining Lars calls matched
within relative prediction and normalized normal-equation thresholds
of 1e-8. The observed excess sum of squared errors is approximately
4.77 and 2.65 respectively. These are selected synthetic observations,
not failure-frequency estimates for real data or all model versions.

The full rank and full-path preconditions matter: early-stopped,
regularized, constrained, rank-deficient and weighted fits are outside
the claim. No model is downloaded or trained on private data.
The receipt does not infer a causal mechanism or patch upstream.

`python -S -B -m unittest test_lars_endpoint_replay` audits the fixed
observations; `python -B lars_endpoint_replay.py` reruns the actual fits
with scikit-learn and NumPy installed.
