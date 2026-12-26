# What can incomplete benchmark evidence establish?

A declared benchmark roster is a different denominator from the set of
available predictions, or the intersection of two models' available
predictions. A missing result is not automatically a known incorrect or
correct result. For binary correctness, without assumptions about the
missing values, exact full-roster bounds are simple.

For N declared tasks, let cA/cB be observed correct counts and mA/mB
be missing counts. The full-roster accuracy difference A−B ranges from
(cA−cB−mB)/N to (cA−cB+mA)/N. Both extremes are attainable by assigning
the missing binary outcomes independently; every integer difference
between the count extremes is feasible. This is a deterministic
identification region, not a confidence interval, p-value or probability.
Use explicit application rules if missing outputs are contractually
scored incorrect, rather than treating this hypothetical uncertainty
as a revised official leaderboard.

## Actual public digits replay

Using scikit-learn 1.8.0, NumPy 2.3.5 and the same 540 held-out public
digits cases and two classifiers from [the paired accuracy study](DIGITS-PAIRED-ACCURACY.md),
both actual predictions match the earlier fingerprints. The complete
results are KNN 533/540 and logistic 530/540.

We simulated unavailable observations only by position in the fixed
test roster: omit A at zero-based positions divisible by 7, B at
positions divisible by 11; the masks do not inspect correctness.
No training, labels, or available prediction values changed.

| View | KNN (A) | Logistic (B) |
| --- | ---: | ---: |
| Complete real outcomes | 533/540 | 530/540 |
| Available-case only (different denominators) | 456/462 | 480/490 |
| Shared observed cases only | 414/420 | 412/420 |
| Full-roster feasible range from masked data | 456/540 to 534/540 | 480/540 to 530/540 |

The two observed-case comparisons favor A, but neither determines the
full-roster winner from the masked data alone. The exact feasible
difference is −74/540 to +54/540; A ahead, B ahead and tie are all
possible. The known complete difference +3/540 lies inside. This does
not allege a defect or actual missingness in the public digits dataset,
or suggest discarding evaluations. It shows why coverage and task
identity are needed when reporting a rank.

## Reproduce and audit

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python digits_missing_accuracy.py
python -m unittest test_missing_accuracy -v
```

The native replay trains the same fixed models, verifies both predicted
array fingerprints and the test index against the prior frozen report.
The offline checks evaluate all masked tables of one to three tasks
against all 4,368 possible binary completions across those tables,
checking bounds and possible orders independently.

For your own trusted local report, supply a **complete declared task
roster**, one unique ID per row, with literal true, false or null for
each model:

```json
[{"id":"q1","a":true,"b":true},{"id":"q2","a":false,"b":null},{"id":"q3","a":null,"b":false}]
```

```sh
python missing_accuracy.py outcomes.json
```

The report uses exact rational scores, counts and possible orderings.
Null available-case or shared-case accuracy means no observations for
that denominator. Missing roster rows cannot be inferred: both unknown
results must still appear in the supplied roster. The checker refuses
duplicate task IDs and non-boolean/non-null scores. It does not check
task provenance, dependencies between unknown results or graded scores.
