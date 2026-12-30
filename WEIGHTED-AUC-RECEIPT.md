# Weighted binary ROC-AUC: record the population, not just the score

A benchmark consumer may have exactly the same rows, labels and prediction
scores, yet change the effective population through sample weights. A
weighted AUC is the probability of a higher positive score under weighted
positive-negative pair sampling, using half credit for ties. An unweighted
report need not match the approved weighted evaluation.

## Native held-out replay

Actual scikit-learn 1.8.0 and NumPy 2.3.5 trained four classifiers on a
stratified 70/30 split of the public sklearn Digits data. The held-out 540
rows and their predictions were held fixed. First the digit-zero-vs-rest
case was checked (76 evaluations, no strict ranking reversal). To avoid
selecting a favorable digit, the expanded study covers **all ten** binary
one-vs-rest targets: uniform weights and every one of the other nine
digit groups weighted eightfold or removed from the effective population
(weight zero). This defines 190 target/weight conditions and four models
per condition. These weight profiles are hypothetical; they do not assert
a real deployment distribution.

All 760 exact sorted-pair counts agree with an independent direct
positive-negative pair enumeration, actual weighted sklearn AUC and
actual row replication according to the integer weights (absolute
floating tolerance 1e-12 for the native scores). Four strict pairwise
model-order reversals relative to uniform weighting were observed in
this local run, for targets 3 and 9. No reversal occurred for target 0.
The observed file includes exact baseline/range fractions, every
reversal and a hash of each target's complete exact pair-count roster.
Rerun the script for the full calculation. Model fitting may vary across
native hardware/BLAS; the CI gate requires independent agreement on
the actual local predictions, not identical model floats across hosts.

```sh
python -m pip install scikit-learn==1.8.0 numpy==2.3.5
python -B digits_weighted_auc_replay.py
python -S -OB -m unittest test_weighted_auc_receipt
```

`weighted_auc_receipt.weighted_auc(labels, scores, weights)` accepts up
to 100,000 rows, exact integer binary labels, finite numeric scores,
and integer weights from zero to 1e9. Sorting and grouping scores
accumulates weighted wins and ties without a quadratic pair matrix.
Zero total weight for either class is **undefined**, not zero AUC.
`compare` verifies an exact rational report against the caller's
independently approved rows and weights. This is not a general ROC
library, a fractional-weight implementation, statistical significance
test, or recommendation to change model selection. It does not infer
the intended cohort or weights from predictions.

[Local captured replay](digits-weighted-auc-observed.json) ·
[Separate multiclass averaging evidence](MULTICLASS-AUC-RECEIPT.md)
