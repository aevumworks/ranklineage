# Mixed-dtype Spearman coefficient acceptance

The [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)
defines Spearman correlation in terms of ranks. The newer
[`spearmanrho`](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanrho.html)
also returns a rank correlation coefficient. Integer event counters above the
binary64 exact-integer limit can lose distinct ranks if promoted to a common
floating dtype before ranking the two variables.

Native SciPy 1.17.0 and 1.18.0 (NumPy 2.3.5), 40 input pairs per version and
two methods: each method incorrectly returned 12 coefficients per version,
relative to the exact midrank oracle. There are 48 mismatches among 160
native calls. Separately ranking each typed operand before invoking either
method matched all 160 coefficient controls. At base 2^60, eight distinct
integer counters paired with small binary64 values could become constant.
These are synthetic coefficient observations, not claims about p-values,
all dtypes, NaN handling, or a maintainer-confirmed defect.

[1.17.0 observations](spearman-rank-117-observed.json),
[1.18.0 observations](spearman-rank-118-observed.json).

The independent standard-library receipt sorts exact Python integers or
decimal tokens and groups ties; twice the average rank is always integral.
The exact centered integer dot product and two sums of squares determine
the coefficient, evaluated to 50 decimal digits. The receipt accepts an
observed coefficient within an absolute 1e-12 tolerance; constant columns
are represented by null.

```sh
python spearman_rank_receipt.py contract.json
```
The contract is an independently prepared JSON object with `x`, `y` (two
aligned finite numeric vectors), and `observed` (the native numeric coefficient
or null). Example: `{"x":[9007199254740992,9007199254740993],"y":[0.5,1.0],"observed":1}`.
No missing values or inference claim. Exit 0 accepts; 1 differs; 2 refuses
invalid inputs. Tests independently compare 200 generated tied rank vectors
to a quadratic rank oracle. Native replay: `python spearman_rank_native.py`.

## Batched labeled matrix and rank reuse

Use the separate stdlib matrix receipt for two to 64 finite aligned columns:
```sh
python spearman_matrix_receipt.py contract.json
```
The JSON contract contains `columns` (ordered unique names and exact numeric
vectors, i.e. `[{"name":"a","values":[1,2]},...]`), `labels` (the delivered
matrix's ordered labels), and `observed` (a square coefficient matrix, null for
undefined). Missing or reordered labels, wrong dimensions, and differing cells
are refused. Row alignment is a caller requirement; this is not a join tool.
The receipt ranks each column once, builds the symmetric integer Gram matrix
of centered twice-ranks, and accepts finite coefficients at 1e-12 absolute
tolerance. No p-value or missing-value policy is inferred.

Two SciPy versions each ran 18 actual six-column matrices (three row counts,
three counter magnitudes, two rotations). Each had 270 mismatched cells out of
648 when passed through a common floating matrix; all 18 separately ranked
controls were accepted in each version. Native int64 Gram multiplication of
these centered ranks matched the independent Python integer Gram in all 36
cases. The bound n<=100000 ensures the sum of n terms each at most (n-1)^2
fits int64. See [1.17.0 native matrices](spearman-matrix-117-observed.json)
and [1.18.0 native matrices](spearman-matrix-118-observed.json).

```sh
python -S spearman_matrix_benchmark.py
```
In one local 6,000-row, 20-column benchmark, rank reuse reduced median
runtime from 4.69 s to 0.374 s (12.55x versus our repeated exact pairwise
sorting, not versus SciPy). All three runs produced identical integer Gram
hashes. See [the measured run](spearman-matrix-benchmark.json).

For a separately approved `{"columns":[...]}` input, use
`python spearman_matrix_receipt.py input.json --compute` to generate labeled
numeric coefficients and explicit nulls. The exact Gram evidence and
comparison remain available through the independent matrix receipt contract.

## Actual CSV-to-checked matrix delivery

The following complete example requires only Python 3.10+. Approve the original
source digest and ordered named rows/columns independently, then run the staged
producer and reviewer. The pinned invented [CSV](spearman-csv-demo/measurements.csv)
and [approval](spearman-csv-demo/approved.json) are provided.

```sh
python -S spearman_csv_stage.py stage spearman-csv-demo/measurements.csv spearman-csv-demo/approved.json matrix.json --plan-sha256 0484f74572bcc8e9e6af8992a1607309196b671c1afac7d1994359e7e9354057
python -S spearman_csv_stage.py review spearman-csv-demo/measurements.csv spearman-csv-demo/approved.json matrix.json --plan-sha256 0484f74572bcc8e9e6af8992a1607309196b671c1afac7d1994359e7e9354057
```

The approved source is parsed directly as bounded UTF-8 CSV numeric tokens;
row identities are exact text and must match the approved order. Later matrix
delivery includes the two input digests, row count and ordered column labels.
An independent frequency-table midrank producer stages its output, checks the
delivered JSON against the positional-sort matrix receipt and publishes only
to a new path. Missing/nonfinite values, duplicate/missing rows or columns,
source/plan changes and existing outputs are refusals. The two digest pins are
not a signature or proof of who approved the contract.

Two real pandas/SciPy combinations wrote/read 12 CSV files (3 counter bases,
2 row counts per combination); the common NumPy matrix path had eight rejected
files and 88 mismatched cells. All 12 exact stages and independent reviews passed
without changing source bytes. See [pandas 2.2.3/SciPy 1.17.0](spearman-csv-223-observed.json)
and [pandas 3.1.2/SciPy 1.18.0](spearman-csv-312-observed.json). These are
coefficient tests only, not inference or a general CSV import policy.
