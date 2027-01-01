# Temporal split receipt: row gap is not elapsed time or label availability

A time-ordered train/test split can still expose training labels that would not
be available at the first test prediction. On irregular or repeated
timestamps, a fixed number of excluded samples may not equal an elapsed-time
gap. This is particularly important when evaluating forecasting systems.

Compare the **actual exported fold IDs** to an independently approved sample
identity/time roster. No model is trained or scored.

```sh
python -S -B temporal_split_receipt.py approved.json folds.json --require-approved-sha256 APPROVED_SHA256
```

Example approval schema (integer ticks in one caller-defined common timebase):

```json
{"schema":"temporal-split-v1","minimum_gap_ticks":1,"rows":[
  {"id":"a","prediction_tick":10,"label_available_tick":12},
  {"id":"b","prediction_tick":15,"label_available_tick":17}
]}
```

Actual memberships:

```json
{"schema":"temporal-folds-v1","folds":[{"id":"first","train":["a"],"test":["b"]}]}
```

Explicit **strict** policy: each training label must be available strictly
before the earliest test prediction tick minus the approved elapsed gap.
A label exactly on that cutoff is rejected. Same/future prediction rows,
shared train/test IDs and late labels are counted separately; those counts
can overlap. Unknown or repeated IDs and empty folds are unavailable.
Policies and times are supplied by the caller: the verifier does not infer
timestamps, true data availability, appropriate embargo, test coverage,
feature derivation, future label horizons, or any other source of leakage.
It cannot establish model validity or prediction accuracy. Exit 0 match,
1 mismatch, 2 unavailable. No data or IDs are printed other than fold labels
and aggregate counts. Keep the raw evidence private.

## Reproduce with actual scikit-learn splits

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0 scikit-learn==1.8.0
python -B temporal_split_replay.py
```

Five invented datasets, four explicit row gaps (0, 1, 3, 5), three folds
apiece: 20 native TimeSeriesSplit calls, 60 folds. 40 actual receipt CLI
calls compare native memberships and independently filtered controls. Under
the specified strict reference policy, 26 of 60 native folds contain
92 late-label training row occurrences; 10 of 20 native split runs fail.
The independently purged controls preserve every test roster and exclude
those 92 row occurrences; all 60 resulting nonempty folds pass. This is a
demonstration of a specific additional acceptance requirement, not a claim
that scikit-learn promises this guarantee or contains a splitter bug.
For example, with row gap 1 and variable horizons, equal-size test folds span
10, 10 and 20 ticks; 1, 0 and 4 training labels fail the specified availability
cutoff. Removing data can affect statistical power and is not automatically the
appropriate scientific design.

[Recorded native evidence](temporal-split-observed.json).
[Official TimeSeriesSplit documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html)
documents equally spaced observations for duration comparability and gap in
samples. [Common leakage pitfalls](https://scikit-learn.org/stable/common_pitfalls)
explains why information unavailable at prediction time can distort evaluation.
