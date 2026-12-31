# A threshold sweep can change its own input

[scikit-learn #35849](https://github.com/scikit-learn/scikit-learn/issues/35849)
reports that LabelBinarizer inverse_transform changes sparse score storage.
Reusing the object for the next threshold can make a valid-looking F1
curve depend on the sweep order.

The receipt compares each observed threshold's full prediction roster
against independently approved exact binary64 scores, using an explicit
strict greater-than threshold policy. It binds each step to the approved
source snapshot digest, separately flags source mutation, and calculates
exact micro-F1 and the complete tied-best threshold set. Source digests
are capture attestations, not proof of a capture process's honesty.
This checks binary and multilabel evaluation of a fixed source, not
calibration/test splitting or multiclass argmax.

## Native replay

Each of scikit-learn 1.8.0 and 1.9.1 runs binary and multilabel controls,
dense plus CSR/CSC matrix and array forms, all six permutations of three
exact binary64 thresholds, and two producer paths: reuse the same input
or pass a new copy for every call. The collector hashes original source
storage (type, shape, dtype, values, sparse indices and indptr) before
and after each call. Independent predictions and F1 match the receipt.

| Per version | Reuse | Fresh copy |
| --- | ---: | ---: |
| Actual threshold calls | 180 | 180 |
| Predictions disagree | 96 | 0 |
| Original source differs after call | 144 | 0 |
| Changed best-threshold set / 60 sweeps | 48 | 0 |

The sparse copies themselves can be mutated, but the approved source
never changes in the fresh-copy path. In the selected binary example,
the correct ascending sweep's F1 values are 3/4, 6/7, 4/5 and the best
threshold is 0.5. Reuse produces 3/4 at all three thresholds, a false tie.
These are finite synthetic controls; no model accuracy claim.

```sh
python -B sparse_threshold_sweep_replay.py
python -S -B -m unittest test_sparse_threshold_sweep_receipt -v
```
The first command requires scikit-learn/SciPy/NumPy; the receipt and the
second command use only Python. The exact captured reports are pinned.

Use the CLI with a separately approved plan containing source_sha256,
ordered labels, rows (id, boolean truth vector, canonical binary64 score
hex vector) and thresholds_hex. The observed list contains one row per
threshold with threshold_hex, source_before_sha256, source_after_sha256,
and rows (id, boolean prediction vector in the approved label order).
```sh
python -S -B sparse_threshold_sweep_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 matches, 1 discrepancy, 2 invalid or unavailable evidence.
Every threshold must be present exactly once. The complete best-set is
not reported for incomplete evidence. A correct first prediction does not
excuse mutation of the approved source. This receipt is not a general
recommendation to select a threshold on the test set.

## Try real captures without numerical dependencies

```sh
python -S -B try_sparse_threshold_sweep.py
```

This replays actual captured producer rows and storage digests from both
reviewed scikit-learn versions, using the published standard-library CLI.
Each version includes binary CSR matrix and multilabel CSC array, two
sweep orders and two input ownership policies (eight genuine sweeps,
24 actual threshold calls). The four fresh-copy cases pass; all four
reuse cases fail with source mutation and wrong predictions. Three
additional explicitly synthetic controls check: correct predictions with
a mutated source digest, a missing threshold, and an invalid plan pin.
The 22 CLI verdicts across both versions preserve all plan/output bytes
and run in temporary Unicode/space filenames.

The actual captures can be regenerated with
`python -B capture_sparse_threshold_sweep.py` in each pinned numerical
environment. They are independently byte-pinned; neither native dependencies
nor a download is needed for the receipt trial after obtaining this source.
