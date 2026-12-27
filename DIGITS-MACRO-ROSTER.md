# Fixed-cohort macro-F1 can rank models differently when the class roster varies

Scikit-learn's [F1 documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.f1_score.html)
allows an explicit label list. Without one, the metric's observed
class list is based on both truth and predictions. On a truth-selected
cohort this can create a different macro denominator for each model.

Four synthetic rows have truth `0,0,1,1`. Model A predicts
`0,0,0,2`; model B predicts `0,0,0,0`. Predicted classes outside the
cohort are still errors, not removed from the input.

| Model | Explicit cohort labels [0,1] | Observed truth/prediction union | Observed macro F1 |
| --- | ---: | --- | ---: |
| A | 2/5 | [0,1,2] | 4/15 |
| B | 1/3 | [0,1] | 1/3 |

A has a higher score with the explicit denominator; B wins with
the model-dependent union. Neither policy is automatically appropriate
for every evaluation. Outside predictions still contribute false
negatives for true selected classes in both policies.

## Actual held-out Digits replay

The fixed test split and seven models from
[the earlier weight study](DIGITS-WEIGHT-REPLAY.md) are reused; test index
and all prediction hashes match. Between comparisons no predictions or
cohort rows change. Every one of the 45 pairs of truth digits selects
a cohort, scored under both policies with zero_division=0. Exact
rational calculations independently agree with native scikit-learn
1.8.0 on all 630 model/policy scores.

- 945 model-pair relations; 42 strict reversals.
- One changed winner: the cohort containing only truth labels 4 and 8.

| Model | Explicit two-class score | Observed labels | Observed score |
| --- | ---: | --- | ---: |
| KNN-3 | 49/50 = 0.9800 | 1,4,6,8 | 49/100 |
| Logistic regression | 10649/10914 ≈ 0.9757 | 1,4,8 | 10649/16371 |

The first wins with a shared two-class denominator; the second wins
under the observed-label policy. KNN has four predictions outside the
cohort and logistic three. An error into an additional absent class
increases the observed denominator separately from the false-negative
effect. The results describe the fixed authored evaluation design,
not a cross-validation retraining, statistically significant advantage
or real-world leaderboard accuracy.

```sh
python -m pip install scikit-learn==1.8.0 numpy==2.3.5
python digits_macro_roster_replay.py
python -m unittest test_macro_roster_receipt -v
```

See [observed JSON](digits-macro-roster-observed.json) for the matched
prediction hashes and every reversed pair.

## Audit your own paired rows

Use one JSON array with unique IDs, a truth label, and all models'
predictions on each row. Labels are literal strings:

```json
[
  {"id":"1","truth":"0","predictions":{"a":"0","b":"0"}},
  {"id":"2","truth":"0","predictions":{"a":"0","b":"0"}},
  {"id":"3","truth":"1","predictions":{"a":"0","b":"0"}},
  {"id":"4","truth":"1","predictions":{"a":"2","b":"0"}}
]
```

```sh
python macro_roster_receipt.py pairs.json --label 0 --label 1
```

An optional `--require-common-roster` exits 1 if any observed label
union differs from the explicitly selected roster, even if ranks are
unchanged. Exit 2 means invalid/unavailable evidence. The tool compares
the truth-selected cohort with a shared roster versus model-dependent
observed labels using zero for undefined class F1. It reports absent
fixed labels, outside predictions, exact ties and reversals. It does
not select an evaluation policy, validate data provenance, or infer
missing predictions.
