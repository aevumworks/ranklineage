# Reuse exact duplicate features during offline power transformation

The public [PowerTransformer optimization discussion](https://github.com/scikit-learn/scikit-learn/issues/35930)
concerns redundant computation within Yeo-Johnson fitting. This independent
experiment addresses a different redundancy: identical columns in a fixed
numeric feature matrix. It uses only public fit_transform; no solver or
objective modification and no upstream patch.

The adapter canonicalizes input to native float64 Fortran layout. It groups
columns by their complete byte string, not rounded values, approximate
correlation, a hash alone or numeric equality. Fit only representative
columns using the actual scikit-learn estimator, then reconstruct the
original column order and lambda roster. Duplicate columns remain
distinct in the delivered matrix, including when a caller edits the output.
No learned feature disappears. Signed-zero differences are not deduplicated.

Two actual releases (scikit-learn 1.8.0 and 1.10.0, NumPy 2.3.5,
SciPy 1.17.0) each ran 36 bounded panels: three matrix sizes, repetition
1/3/6, C/F caller layout, standardization on/off; mixed signs, partial
NaN, constant and signed-zero columns. Within each tested runtime,
all 72 complete outputs and all lambda rosters match the canonical
full native computation byte-for-byte. Original input bytes are unchanged.
The accumulated duplicate-column processing avoided is 700 per version;
this is not the number of optimizer calls, since constant columns
may already bypass optimization.

```python
from power_column_reuse import transform
Y, lambdas, receipt = transform(X, standardize=True)
```

```sh
python -m pip install scikit-learn==1.10.0 numpy==2.3.5 scipy==1.17.0
python -B power_column_reuse_native.py
python -B -m unittest power_column_reuse_checks
python -B power_column_reuse_benchmark.py
```

The contract is an offline fit_transform of one fixed, bounded native
float64 ndarray, Yeo-Johnson only, not a drop-in fitted estimator or a
transform for future observations. Infinities and all-missing columns
are refused. Canonical Fortran layout defines the full native reference;
arbitrary memory layouts/runtime versions can change numerical operations.
No approximate dedup, general training-speed claim or causal claim.
The byte keys also use memory; if columns are mostly unique, little
computational benefit is expected.

A separate three-repeat local benchmark on 256 rows and 8 unique columns
compared one copy versus eight copies (64 columns). Median full/compact
times were 0.616/0.070 s (1.8.0) and 0.562/0.067 s (1.10.0) for repeated
columns, roughly 8.7x and 8.3x. With only eight unique columns the times
were nearly equal (0.073/0.074 and 0.073/0.065 s). The captured
timing JSON describes a small local run, not a universal guarantee;
all measured results were required to match exactly.

## Reuse fitted state without incorrectly reusing held-out values

Duplicating a training column does not mean that future feature values
are identical. The companion fitted adapter uses a compact public
PowerTransformer fitted once on exact-duplicate training groups.
At inference it groups current byte-identical values only within
the same fitted-state group. Divergent held-out values run separately,
even when they shared training state; equal held-out values in different
training groups are not merged. All original columns are reconstructed.

```python
from power_fitted_reuse import FittedColumnReuse
model = FittedColumnReuse(standardize=True).fit(X_train)
Y_test = model.transform(X_test)
lambdas = model.lambdas_
```

This is a separate fit-then-transform adapter, not a replacement for
the earlier fit_transform contract or a cloneable sklearn estimator.
It calls the fitted compact native estimator in rounds, using one
current value column per fitted group; filler output for smaller groups
is discarded. Excessively unbalanced schedules (more than four times
the original feature count in fitted-group × rounds) are refused
rather than claiming an inference speedup. Native canonical float64
Fortran layout, finite or partially missing training values, at
most 4,096 columns and two million elements; all-missing inference
columns are allowed.

In actual scikit-learn 1.8.0 and 1.10.0, three training sizes, two
standardization modes and three held-out patterns per version (same,
partially diverged and all distinct) gave 36 held-out matrices.
Every original lambda and every returned held-out element of numeric
data agreed byte-for-byte with the full native fit-then-transform
reference. Identical held-out values needed one round, partially
diverged inputs two, all distinct the original duplicate multiplicity.
Training and test bytes were unchanged. These are bounded independent
native controls, not a universal inference-performance or estimator
compatibility guarantee.

```sh
python -B power_fitted_reuse_native.py
python -B -m unittest power_fitted_reuse_checks
```
