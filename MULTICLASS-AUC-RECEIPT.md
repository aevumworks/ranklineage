# Macro ROC-AUC needs a declared multiclass aggregation

A macro average over one-vs-rest scores and a macro average over
one-vs-one scores do not assign the same weight to negative classes
when supports differ. See the [scikit-learn ROC-AUC reference](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.roc_auc_score.html).

For each directed class pair (i,j), retain exact twice-wins-plus-ties
and both class supports. OvR pools comparisons against all other
classes before averaging over positive classes. OvO averages each
directed pair's fraction uniformly (equivalent to averaging two
directions for each unordered pair). Missing pairs, duplicate pairs,
zero supports and impossible counts are refused.

Native replay: scikit-learn 1.8.0 and NumPy 2.3.5, the bundled Digits
dataset, 70/30 stratified split at seed 42. Train logistic regression,
GaussianNB, 5-NN and a depth-8 tree once. Compare the first 40 held-out
rows per class with ten predetermined cohorts of 40 rows for one
class and five for every other class. Predict once, use identical
row membership and scores for both aggregations.

- 44/44 model/cohort pairs matched both native AUC calculations
  using independent pair counting.
- All four balanced cases agree across modes. 27/44 cases overall
  differ when mode changes.
- Largest observed gap: GaussianNB, emphasis on digit 3, OvR
  2129/2250, OvO 4307/4500 (about 1.09 percentage points).
- No strict ranking reversal was observed among these four classifiers.
  This is a metric-definition experiment, not a claim of model superiority.

```sh
python -S -B -m unittest test_multiclass_auc_receipt
python -B digits_multiclass_auc_replay.py
```

For approved supports and pair counts, `review(support, counts, mode,
reported)` compares an exact rational report without a machine-learning
dependency. This does not certify the upstream sample or probability
identity; retain those independently, along with the label order.
