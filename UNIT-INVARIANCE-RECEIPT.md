# Prediction invariance under a change of feature units

[scikit-learn #35891](https://github.com/scikit-learn/scikit-learn/issues/35891)
reports a numerical rank change when independent feature columns differ in
scale. This study uses a separate deterministic synthetic design: two
orthogonal integer columns, exact targets 2a + 3b (with or without intercept
10), and four held-out rows. Feature units are changed without changing
the underlying target. The expected rank two and held-out values are derived
from the known design, not from a fitted model.

## Native fit evidence

Two scikit-learn versions, NumPy 2.3.5 and SciPy 1.17.0. For each version:
two intercept settings, two scale axes, seven factors from 1 through 10^10,
and three treatments (default, tol=1e-15, explicitly divide by the known
units). A separate genuinely collinear design is checked in each treatment.

| Version | Default full-rank and prediction match | Low tolerance | Explicit original units |
| --- | ---: | ---: | ---: |
| 1.8.0 | 28/28 | 28/28 | 28/28 |
| 1.9.1 | 14/28 | 28/28 | 28/28 |

Every mismatch in the newer default fit had rank one instead of two; the
largest absolute held-out prediction error was 12 in these artificial units.
All six collinear controls retained rank one and correct fitted predictions.
The scale boundary varies by column and floating-point calculation. This is
not a general recommendation to remove rank truncation or always choose a low
tolerance: true rank deficiency and ill-conditioned real data require separate
review. The normalization is a known-unit control, not a fitted preprocessing
policy.

```sh
python -m pip install scikit-learn==1.9.1 numpy==2.3.5 scipy==1.17.0 narwhals==2.28.0
python -B unit_invariance_replay.py
```

## Replay captured predictions without model fitting

Run `python -S -B try_unit_invariance.py` in an ordinary Python installation.
This executes 18 CLI verdicts against two byte-pinned native binary64
captures, preserving each independently approved plan and observed output.
The newer default fits disagree on three sample IDs for each scaled axis.
Separate controls cover ordering, missing IDs, rank-only mismatch and an
incorrect approval pin. No sklearn, NumPy, model fitting or network access
is needed for this replay. Native raw floating-point bits can vary by BLAS;
the native study independently checks its declared tolerance and rounded
results rather than requiring all raw bits across platforms.

## Apply to an independently approved paired prediction roster

For a reviewed baseline or known ground truth, create a JSON plan containing
`expected_rank`, `absolute_tolerance_hex` (canonical finite Python
`float.hex()`), and `predictions` entries with a stable `id` and
`prediction_hex`. The observed JSON contains `rank` and `predictions` in
the same per-row format, captured from the actual scaled execution. Preserve
the approved plan digest before fitting.

```sh
python -S -B unit_invariance_receipt.py approved.json observed.json --plan-sha256 PIN
```

The independent standard-library check compares exact rational values of the
binary64 inputs, checks the rank separately, and reports changed/missing/extra
IDs and duplicate occurrences. Reordering does not change identity. Exit 0
requires the selected rank and all per-row predictions to match; exit 1 is a
known mismatch, 2 invalid or unavailable evidence. The check does not fit,
infer true rank, establish causal or statistical validity, or modify inputs.
