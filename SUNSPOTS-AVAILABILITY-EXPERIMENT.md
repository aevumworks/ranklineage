# Real forecasting data: label availability can change the reported score

A public-domain retrospective experiment on the 309 annual sunspot values
(1700–2008) from the National Geophysical Data Center, distributed by
[statsmodels v0.14.6](https://github.com/statsmodels/statsmodels/blob/v0.14.6/statsmodels/datasets/sunspots/data.py).
The exact [CSV](temporal-sunspots/sunspots.csv) and its SHA-256 are recorded in the
[fixed design](temporal-sunspots/plan.json) (SHA-256
`0954e1dcf3a3dcc312aabd2002075c6a1777e81b266c245d232799bf1cc9c20b`).
The design was fixed before fitting, not an externally registered study.

Origins are 1704–1998 for every horizon (1, 3, 5, 10 years), with five observed
lag values through each origin inclusive. Five expanding train/test folds
have 20 identical test origins per horizon. The end of the target year is an
explicit **retrospective proxy** for label availability, not evidence of when
the historical observations were actually published or revised. Compare
native row-gap-zero training with the same training membership purged of labels
not strictly available before the first test origin. Three fixed models
(Dummy mean, Ridge with alpha 1, KNN with 5 uniform neighbors), no tuning.

## Reproduce all results

```sh
python -m pip install numpy==2.3.5 scipy==1.17.0 scikit-learn==1.8.0
python -B sunspots_availability_replay.py > actual.json
python -S -B verify_sunspots_availability.py actual.json
```

20 native fold audits reject unavailable labels under the specified policy;
20 filtered folds pass. Tested 120 actual model fits, yielding 60 paired
MAE comparisons with identical test rosters. This is a descriptive grid, not
60 statistically independent experiments. Removing late labels produces
higher MAE in 40 comparisons, lower in 13, equal at reported precision in 7.
Filtered-minus-native differences range from −0.942 to +1.263 sunspot units.
All horizons and directions are reported; the result is not evidence that
filtering necessarily increases error or that one model is best.

| Horizon | Mean paired MAE difference (filtered − native) |
| ---: | ---: |
| 1 | +0.01802 |
| 3 | +0.10249 |
| 5 | +0.10240 |
| 10 | +0.07650 |

Complete [per-fold predictions and metrics](temporal-sunspots/observed.json).
An independent standard-library verifier uses the pinned observations and
test-year roster to recompute all 120 MAEs and 60 paired deltas from 2,400
recorded numerical predictions, using a 0.000002 absolute tolerance for
rounded exports. It rejects omitted/duplicate pairs, omitted predictions and
changed scores. It does not establish the model implementation or historical
feature availability; the separate native replay generates those predictions.

This is neither a production forecasting recommendation nor a comprehensive
leakage detector. See the [temporal membership receipt](TEMPORAL-SPLIT-RECEIPT.md)
and [official scikit-learn time-series documentation](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.TimeSeriesSplit.html).
