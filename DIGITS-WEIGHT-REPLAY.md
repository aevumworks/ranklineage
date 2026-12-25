# The winner depends on which errors matter

A small real-data control using scikit-learn's bundled handwritten digits,
not a new benchmark leaderboard or a claim about future model quality.
We first fit seven ordinary classifiers on one stratified 70/30 split
(random state 42). On the 540 held-out examples (52–55 per class),
accuracy, macro-F1, and weighted-F1 all gave the same ordering. This
negative result matters: different metrics do not automatically change rankings.

Next, hold **all predictions and test membership fixed** and explicitly
reweight each of the ten digit classes in turn by 10× (all others 1×).
These ten hypothetical error priorities are not asserted to be real-world
class prevalences or requirements. Compare exact weighted accuracies
using integer hit counts, and independently verify them using sklearn's
per-sample weighted accuracy. No model is refitted for a weight policy.

| Class upweighted | Winner | Strict reversals vs. unweighted ordering |
| --- | --- | ---: |
| 0 | KNN (3) | 1 |
| 1 | KNN (3) | 2 |
| 2 | KNN (3) | 0 |
| 3 | KNN (3) | 1 |
| 4 | KNN (3) | 0 |
| 5 | KNN (3) | 1 |
| 6 | KNN (3) | 0 |
| 7 | KNN (3) | 0 |
| 8 | Logistic | 1 |
| 9 | Logistic | 2 |

On the original split KNN scored 533/540 versus logistic's 530/540.
For digit 8 the two classifiers correctly identify 48 and 49 out of 52;
for digit 9 they identify 52 and 53 out of 54. Multiplying either class's
error importance by ten reverses their ordering. Across all ten policies,
8 of 210 pair-policy comparisons strictly reverse; the winner changes
in two. Ties are reported separately. All 70 weighted scores agree with
independent row-level sklearn calculation.

```sh
# Observed with Python 3.12.16, sklearn 1.8.0 and NumPy 2.3.5
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python digits_weight_replay.py
python -m unittest test_digits_weight_replay -v
```

`digits-weight-observed.json` includes the split index and prediction
fingerprints, exact class support/hits, score formulas' exact rational
outputs, and all pair reversals. The default offline test independently
replays the frozen counts without training or installing dependencies.
The native script performs the real training and cross-check. Library
versions or numerical differences may affect model predictions. The
nearest-centroid model emitted a zero within-class feature variance
warning in this run; its prediction was still evaluated. These scores
concern this single split, with no hyperparameter tuning, no uncertainty
or statistical superiority claim, and no paid model service.
