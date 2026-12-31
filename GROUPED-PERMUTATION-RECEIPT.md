# Group-preserving permutation acceptance

A permutation test may preserve the global label count and even the
observed score while violating the approved within-group shuffling rule.
[scikit-learn #35854](https://github.com/scikit-learn/scikit-learn/issues/35854)
reports a metadata-routing difference. This is an independent offline
experiment; the issue is awaiting triage and no upstream change is made.

Actual scikit-learn 1.8.0 / NumPy 2.3.5 / SciPy 1.17.0. Two invented
label rosters (constant within each group, and mixed), four seeds,
routing off/on, 19 permutations per run. The actual private shuffle
function is wrapped only to record its input group presence and output
labels; the original function is called unchanged. GroupKFold and a
deterministic decision tree execute locally.

| Roster | Routing | Recorded permutations | Wrong within-group multiset |
|---|---|---:|---:|
| Constant | Off | 76 | 0 |
| Constant | On | 76 | 76 |
| Mixed | Off | 76 | 0 |
| Mixed | On | 76 | 71 |

All 304 permutations preserved the global label multiset. The constant
roster observed score was 1 in both modes; its upper-tail plus-one
permutation p-value was 1 with routing off and 1/20 with routing on in
all four seeds. The p-value formula itself checks out on the invalid
null sample: correct arithmetic cannot repair an invalid shuffling rule.

```sh
python -S -B -m unittest test_grouped_permutation_receipt
# Optional native replay:
python -m pip install numpy==2.3.5 scipy==1.17.0 scikit-learn==1.8.0
python -B grouped_permutation_replay.py > actual.json
```

## Independent receiver

Approve JSON with aligned integer `groups` and `labels`. The recorded
output is a JSON array of integer label vectors, one per permutation
in original row order. Compare each group's exact label multiset.

```sh
python -S -B grouped_permutation_receipt.py plan.json recorded.json --require-plan-sha256 APPROVED_PLAN_SHA256
```

Exit 0 matches the required multiset, 1 differs, 2 unavailable. Inputs
are not modified. This checks a necessary within-group invariant, not
statistical exchangeability, permutation uniformity, actual hidden
row identity, model validity or significance in a real dataset. Score
equality alone does not establish group preservation.
