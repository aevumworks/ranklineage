# Exact finite weighted quantiles of sparse columns

[scikit-learn #35903](https://github.com/scikit-learn/scikit-learn/issues/35903)
describes a need for sparse weighted preprocessing. The reporter has a
proposed implementation and the issue awaits triage. This independent
tool does **not** implement sklearn's QuantileTransformer, interpolation,
normal-output transformation, subsampling or fit. It checks the narrower
explicit integer-weight inverse-CDF contract.

A plan lists one nonnegative integer weight per row, each column's stored
`[row_index, integer_value]` coordinates, rational probability pairs, and
a required `implicit_zero_policy` of `include` or `ignore`.
For inclusion, the implicit-zero mass is total row weight minus the sum
of weights of explicitly stored row coordinates. Explicit zeros always
retain their positive mass. For omission, only stored coordinates count.
Duplicate row coordinates are rejected, not silently combined. Values
are exact integers in ±2^53; weights are in [0, 2^31−1]. A column without
positive included mass returns null, meaning unavailable rather than a
numeric result. The calculation does not densify the matrix or expand
integer weights.

```json
{"weights":[2,3,4],"columns":[[[1,0],[2,5]]],"probabilities":[[0,1],[1,2],[1,1]],"implicit_zero_policy":"include"}
```

```sh
python -S -B sparse_weighted_quantile.py plan.json --plan-sha256 APPROVED_DIGEST
python -S -B -m unittest test_sparse_weighted_quantile
python -B sparse_weighted_quantile_replay.py
```

The source is read-only; the caller must check null columns before treating
the output as a complete feature roster. The standard-library tests
compare all 3,456 small combinations against independently expanded
integer weights, including zero weights and explicit/implicit zeros.
The native control builds actual SciPy CSC matrices (retaining stored
zeros) and invokes NumPy weighted inverse-CDF on dense individual
columns or the stored values. For each of SciPy 1.17.0 and 1.18.1 with NumPy 2.3.5, in 48 plan cases, 185 native positive-mass
column calls with seven exact binary probabilities (1,295 quantile
decisions) agreed; seven columns lacked positive included mass. Across both versions all 2,590 finite decisions agreed.

On a local 40,000-row, 32-column synthetic plan with 8,192 stored
coordinates and 1.28 million logical values, all five alternating
runs gave the same quantiles. Including CSC construction and dense
column materialization, the native control took 0.0711 s median
versus 0.00579 s for the sparse integer method (about 12×).
This is a bounded counts-and-values comparison, not a production
QuantileTransformer benchmark or general performance promise.

[1.17.0 native observations](sparse-weighted-quantile-117-observed.json) · [1.18.1 native observations](sparse-weighted-quantile-118-observed.json).
[Benchmark results](sparse-weighted-quantile-benchmark.json).
