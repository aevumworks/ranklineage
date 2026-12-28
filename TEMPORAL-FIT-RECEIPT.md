# Forward evaluation: are training labels actually available?

A chronological row split is not enough when labels become known after an outcome settles (for example a return window, service resolution or multi-day forecast). A split gap in **rows** is not a time or settlement guarantee on irregular observations.

In a fixed synthetic 90-row replay, real scikit-learn 1.8.0 `TimeSeriesSplit` supplied four folds for each gap. Observations arrive at irregular integer ticks; most labels settle two ticks later, every ninth settles 90 ticks later. There is no train/test sample-ID overlap. The fit cutoff is explicitly assigned to the first test prediction instant, and the selected policy allows availability exactly at that instant.

| Gap (rows) | Unavailable training labels across the four folds |
|---:|---|
| 0 | 3, 3, 4, 4 |
| 2 | 3, 3, 4, 3 |
| 5 | 3, 3, 3, 3 |
| 10 | 2, 2, 3, 2 |

All 16 native folds violate the selected label-availability contract. Removing only rows whose labels arrive after the cutoff makes all 16 pass without altering the test roster. This is an auditable temporal membership result, not an estimator accuracy claim or recommendation to remove rows automatically. The new gate also identifies feature values becoming available after their associated prediction instant.

## Use with an existing evaluation

Provide separately captured train/test sample rosters with unique IDs and a common integer timestamp unit (e.g. UTC microseconds); each header must be:

```csv
sample_id,prediction_tick,feature_ready_tick,label_ready_tick
```

Use the independently recorded model-fit cutoff, not a cutoff selected after examining results. A feature-ready timestamp must represent the latest availability of **all** information used to compute the row's features. A label-ready timestamp is when the label actually became available, not its nominal event date. The test label may become available later than model fit: it is not training information.

```bash
python -S temporal_fit_receipt.py temporal-train.csv temporal-test.csv --fit-cutoff 200
```

Exit 0: the declared temporal contract matches. Exit 1: violations. Exit 2: invalid/unavailable input. The receipt outputs counts by independent violation category, exact source-byte SHA-256 values and the cutoff, not customer/sample IDs. It cannot establish whether supplied timestamps are truthful, whether derived features use untracked future information, or whether all legitimate observations were included. The inclusive cutoff must be adapted by the caller to real event ordering (e.g. use finer timestamp precision). A fixed fit cutoff is appropriate to one fold/runtime fit; separate rolling refits require separate receipts. No mutation or retraining is performed. Combine this with the independent [fit roster receipt](fit_roster_receipt.py) and feature/lineage overlap tests.

## Replay

```bash
python -m pip install scikit-learn==1.8.0
python temporal_fit_replay.py
python -S -m unittest test_temporal_fit_receipt -v
```

[Observed native fixture results](temporal-fit-observed.json) retain exact per-fold counts, including the ready-label control.
