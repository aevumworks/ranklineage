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

## Apply to an actual prediction delivery

Pin the reviewed design, including the target, ordered row IDs and
explicit intercept/tolerance policy, separately from the producer.
For example:

```json
{"fit_intercept":true,"tolerance":1e-8,"rows":[{"id":"r1","features":[0],"target":1},{"id":"r2","features":[1],"target":3},{"id":"r3","features":[2],"target":5}]}
```

The delivered JSON array contains only `id` and `prediction` values:

```json
[{"id":"r1","prediction":1},{"id":"r2","prediction":3},{"id":"r3","prediction":5}]
```

With NumPy installed:

```sh
python -B lars_endpoint_file_review.py approved.json candidate.json --plan-sha256 EXPECTED_SHA256
```

Exit 0 is a matching complete ordered delivery under the approved
ordinary least-squares contract; exit 1 means missing/extra/reordered
rows or numerical difference; exit 2 means unavailable (invalid inputs,
wrong pin, missing NumPy, unsupported design or failed solver). Values
must be finite, at most 1e12 in magnitude; 4 MiB per input, 10,000 rows
and 128 feature columns maximum. Full column rank including the explicit
intercept and condition number at most 1e8 are required; tolerance must
be 1e-12 through 1e-4. Predictions are compared with an independently
computed NumPy least-squares solution on the approved design. The
relative prediction error and normalized normal equation residual are
reported separately; the receiver does not import or run the producer
model and does not edit either file. Hashes are not authentication and
may be sensitive when shared.

This is a training-design endpoint acceptance check only. Do not apply
it to a held-out performance claim, partial path, penalized or weighted
model as though those were ordinary unweighted least squares.

`python -B -m unittest lars_endpoint_file_native_checks` tests file
states and rank refusal. With both native scikit-learn versions the
`python -B lars_endpoint_file_trials.py` trial produced 384 actual
prediction file receipts: 380 matches, four differences, zero
unavailable. Every verdict matched its independent native reference,
and both files stayed unchanged after each review.
