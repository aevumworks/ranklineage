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

## Check the numerical oracle without a floating-point solver

For small, full-column-rank designs, the separate
`lars_endpoint_exact.py` calculates the ordinary least-squares endpoint
with exact rational normal equations. The actual supplied binary64
values are interpreted as exact rationals, not as intended decimal
inputs. Gauss-Jordan elimination is exact, and the exact residual
orthogonality invariant is checked before the predictions are reviewed.
The squared norm comparisons do not round a square root or use a BLAS
implementation. The oracle is intentionally limited to 64 rows, 10
columns and bounded, finite numeric inputs; it refuses rank deficiency
rather than using a pseudoinverse. It is not a production large-design
solver or a model-quality metric.

```sh
python -S -B -m unittest test_lars_endpoint_exact
```

The tests include the case where an incorrect prediction vector has
an orthogonal residual: the normal-equation check alone passes, but
the independent prediction comparison correctly fails.

With scikit-learn installed, `python -B lars_endpoint_exact_trials.py`
compares actual fits on the same synthetic designs. In both tested
versions the exact-rational verdicts matched all 384 floating-reference
verdicts: 380 accepted, four rejected. No new failure-rate extrapolation
is made. This provides an independent validation of the numerical
reference rather than another model implementation.

### Use the exact file receiver without installing NumPy

For the same approved JSON and delivered predictions, select the small
exact engine explicitly:

```sh
python -S -B lars_endpoint_file_review.py approved.json candidate.json --plan-sha256 EXPECTED_SHA256 --engine exact
```

The default NumPy engine is unchanged. The exact engine supports at most
64 rows and 10 columns including the intercept, and requires exact full
column rank of the supplied binary64 numbers. Unlike the numerical
engine it does not use a condition-number cutoff: the result is the
mathematical check for those represented values, not an assertion that
an ill-conditioned real-world estimator is stable. Numeric inputs are
interpreted as binary64 before rational arithmetic. The receipt reports
separate prediction and normal-equation pass/fail values with the
approved tolerance, not approximate error magnitudes. Both file hashes,
row roster and exit-code semantics are retained.

The dependency-free test is `python -S -B -m unittest test_lars_endpoint_exact_file`.
The native producer comparison checks both engines on the same written
prediction files; it does not require or execute a producer when
checking a supplied file.

Try eight actual CLI file controls with just standard Python:

```sh
python -S -B try_lars_exact_delivery.py
```

The intentionally incorrect three-row prediction has exactly zero
normal-equation residual but is not the endpoint. The trial distinguishes
that from two matching endpoints (one fractional), a missing record,
a reordered delivery, duplicate ID, wrong pin and rank-deficient design.
All files are synthetic, temporary and verified unchanged. No NumPy
installation, native model fitting, network, or user data in this trial.

### Compare several deliveries against one approved design

The exact mode accepts multiple explicit candidate paths:

```sh
python -S -B lars_endpoint_file_review.py approved.json run-a.json run-b.json --plan-sha256 EXPECTED_SHA256 --engine exact
```

For up to 256 candidate files, the receiver reads and solves the pinned
approved design once, and evaluates each candidate independently. Each
result is returned in the supplied order with the same fields and
values as a single-file check. The aggregate is unavailable when any
candidate is unavailable, otherwise different when any is different,
otherwise match. An unavailable approved design yields no candidate
verdicts. This is a single invocation snapshot, not a persistent cache;
a subsequent invocation verifies the pin from scratch.

A local benchmark used 48 actual prediction files made from two
synthetic native fits (repeated deliveries, not 48 independent models).
Every repeated batch and single-file receipt was identical, and inputs
remained byte-identical. Across three runs per version, median total
runtime was 2.057 s vs 0.426 s on scikit-learn 1.8.0 (4.8×), and
1.728 s vs 0.360 s on 1.9.1 (4.8×). The same 24 accepted/24 different
file outcomes were observed. Times are machine-specific observations,
not performance guarantees or CI thresholds. The native benchmark
asserts semantic receipt equality, not a speed threshold.

```sh
python -S -B -m unittest test_lars_exact_batch
python -B lars_exact_batch_benchmark.py
```
