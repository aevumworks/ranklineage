# Equal-fold F1 and pooled F1 are different evaluation policies

Averaging F1 scores across equally sized test folds is not in general
equivalent to summing confusion counts and then computing F1. Even equal
positive support in every fold does not make the reduction linear.

A six-row synthetic counterexample uses two folds with one positive and
two negatives each. Counts are listed as true positives / false positives;
all other confusion entries follow from the declared supports.

| Model | Fold 1 | Fold 2 | Pooled binary F1 | Equal-fold mean |
| --- | --- | --- | --- | --- |
| A | 0 / 0 | 1 / 0 | 2/3 | 1/2 |
| B | 1 / 1 | 1 / 2 | 4/7 | 7/12 |

The winner changes without changing any predictions, fold sizes or positive
support. Neither reduction is automatically more appropriate.

## Actual digits control

Reused the same fixed public scikit-learn digits split and seven models
from [the weight study](DIGITS-WEIGHT-REPLAY.md). The observed test indices
and all seven prediction fingerprints match that earlier run exactly.
Using stratified disjoint partitions of 5, 10, and 20 folds (random
state 42), evaluated all ten one-vs-rest **binary F1** tasks separately.
The pooled and equal-fold values were computed by exact rational
confusion counts, with every value independently checked against native
scikit-learn 1.8.0 F1 on the row predictions (420 comparisons).

Across all 30 configurations and 630 model-pair comparisons, there was
one strict reversal and no changed winners. The reversal is digit 9,
20 folds of 27 rows each:

| Model | Pooled binary F1 | Equal-fold mean |
| --- | ---: | ---: |
| Nearest centroid | 94/117 (0.803419) | 6787/8400 (0.807976) |
| Gaussian NB | 13/16 (0.812500) | 79/100 (0.790000) |

The other 629 pair relations did not reverse or change ties. This is a
bounded descriptive comparison of fixed test predictions, not a
cross-validation training result, statistical significance test, or
evidence that the overall leaderboard winner changes.

```sh
# Actual model replay: Python 3.12.16, scikit-learn 1.8.0, NumPy 2.3.5
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python digits_fold_f1.py
python -m unittest test_fold_f1 -v
```

## Apply to your own binary results

Supply a local JSON array of folds. Each fold has distinct id, positive
and negative support, and the same model roster with true-positive and
false-positive counts:

```json
[
 {"id":"fold1","positive":1,"negative":2,"models":{"A":{"tp":0,"fp":0},"B":{"tp":1,"fp":1}}},
 {"id":"fold2","positive":1,"negative":2,"models":{"A":{"tp":1,"fp":0},"B":{"tp":1,"fp":2}}}
]
```

```sh
python fold_f1.py folds.json
```

The report uses exact fractions, preserves ties and flags pairwise
reversals. It explicitly assigns zero when F1's denominator is zero
(like sklearn with zero_division=0). It cannot establish row identity,
fold disjointness, confusion-count provenance, or choose an evaluation
policy; those must be independently specified. This checks binary F1
only, not a multiclass macro-F1 implementation.
