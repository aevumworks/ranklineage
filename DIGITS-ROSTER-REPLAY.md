# The same number of scored rows can conceal a different evaluation roster

Two models can change rank without changing any prediction if evaluation
rows are omitted and repeated. A row-count check cannot see this.

The actual local scikit-learn 1.8.0 Digits replay uses the existing fixed
stratified split (random state 42) and classifiers (3-nearest neighbors
and standardized logistic regression). On the 540 unique held-out IDs,
KNN gets 533 right and logistic gets 530. There are six KNN-only correct
and three logistic-only correct IDs. We freeze both prediction vectors
and deliberately replace one or two KNN-only evaluation positions with
existing logistic-only positions:

| Controlled roster | Rows | KNN correct | Logistic correct | Unique IDs |
|---|---:|---:|---:|---:|
| Approved | 540 | 533 | 530 | 540 |
| One replacement | 540 | 532 | 531 | 539 |
| Two replacements | 540 | 531 | 532 | 538 |

Two replacements reverse the ranking while row count remains unchanged.
Because one replacement changes the paired difference by at most two,
one cannot reverse the original strict margin of three on these fixed
binary outcomes. This is an illustrative deliberate manipulation of
synthetic reweighting on real held-out predictions, not a claim of
dataset duplication, leaderboard fraud or prospective generalization.

```sh
python digits_roster_replay.py | diff -u digits-roster-observed.json -
python roster_audit.py roster.json
```

The roster audit requires a separately approved unique literal task-ID
array and the actual evaluated ID array, e.g.
`{"expected":["001","002"],"observed":["002","002"]}`.
Reordering is allowed; missing IDs, unexpected IDs and duplicates
are reported. Exit 0 means membership matches, 1 means a mismatch,
2 means malformed input. It does not authenticate source IDs, infer
which predictions correspond to IDs, check correctness or inspect
training leakage. The output includes IDs, so review before sharing.
