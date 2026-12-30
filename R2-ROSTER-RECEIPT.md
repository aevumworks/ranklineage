# Same predictions, different regression-score winner

For multioutput regression, a change of measurement units can reverse a
variance-weighted R² ranking even when the physical predictions are unchanged.
Uniform per-target R² is invariant to a consistent nonzero scale change.
Constant targets also need a convention: [scikit-learn documents](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.r2_score.html)
that the default finite replacements are 1 for exact prediction and 0
otherwise; the unmodified values are undefined or negative infinity.

A native scikit-learn 1.8.0 / NumPy 2.3.5 replay executes 498 metric calls:
162 synthetic prediction cases under three native settings, plus 12 actual
calls on three two-model examples. An exact rational oracle agrees with
every checked raw or finite output. In the example:

| Target units | Uniform finite winner | Variance-weighted finite winner |
| --- | --- | --- |
| Original | A (13/16) | B (31/34) |
| Second target ×10, both truth and predictions | A (13/16) | A (55/58) |
| Second target constant | A (13/16) | B (1) |

These are declared metric conventions, not defects. No model training or
real benchmark dataset is claimed. The strict uniform policy refuses to
rank constant-target cases; variance policy refuses when all target
variances vanish, rather than implicitly falling back to uniform weights.

```sh
python -B r2_roster_replay.py
python -S -B r2_roster_receipt.py examples/r2-plan.json examples/r2-predictions.json --require-plan-sha256 b75a49aa779a35f6975608ffa2261fbb8415838ab38701884a0333b60878c75a
python -S -B r2_roster_receipt.py plan.json observations.json --require-plan-sha256 APPROVED_PLAN_SHA256
python -O -S -B -m unittest test_r2_roster_receipt
```

The independently pinned plan has `columns`, `truth`, `models`, and
`policy` (`uniform_finite`, `variance_finite`, `strict_uniform`).
Truth and each model's `rows` are lists of objects with `id` and
`values` (maps of output names to bounded integers). Observations are
objects with `model` and `rows`, in a list. The receipt refuses missing
models/rows or unknown output names and reports per-output SSE, SST,
raw outcome and exact rational scores. It returns 0 for a complete
selected ranking, 1 for missing roster or unavailable ranking, and 2
for invalid evidence. It does not verify model provenance, weighted
samples, floating-point error, or that the selected metric is appropriate
for a domain. [Recorded native results](r2-roster-observed.json).

## Shared exact sufficient statistics

For integer targets, SST is exactly `(n * sum(y²) - sum(y)²) / n`.
The numerator uses unbounded Python integers, so close large values do
not suffer floating-point cancellation. Compute it once for the approved
truth roster, independently of the number of prediction models. A
centered Fraction oracle checked 351 finite, constant and large-offset
cases (two outputs each), and all 498 native metric comparisons still
match the archived report exactly.

On one CPython 3.12 Linux run with 2,048 rows, eight outputs and four models,
the original implementation at 349d3d97322111c03e6bdc9bd7a1d985f0dd169c
had median 0.245 s across three end-to-end in-memory analyses. The revised
implementation took median 0.049 s (approximately 4.96×), with identical
report SHA-256
`4e2ce444f2c59677153229573317c7713a639a6e021a2775fa3f727745d54a36`.
To isolate the arithmetic improvement from shared reuse, the included
benchmark compares both methods with shared truth statistics; the same
machine measured 0.0735 s versus 0.0365 s, roughly 2.0×. Timings are
illustrative, not acceptance thresholds.

```sh
python -S -B r2_moment_benchmark.py
```
