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
