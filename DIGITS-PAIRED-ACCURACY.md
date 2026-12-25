# Equal reported accuracies do not determine paired rank sensitivity

Re-evaluate the same two classifiers and fixed stratified public
scikit-learn digits membership from [the earlier weighting study](DIGITS-WEIGHT-REPLAY.md).
Both prediction fingerprints and the test-set index fingerprint match
that existing experiment exactly. On 540 held-out images, KNN gets
533 correct and logistic regression 530. Their actual responses overlap:
527 both correct, 6 KNN-only correct, 3 logistic-only correct, 4 both wrong.

Now draw 540 cases with replacement from this **empirical paired table**,
always resampling the same case for both classifiers. Count the exact
winner, tie and reversal outcomes. Each of the 540^540 equally weighted
ordered choices corresponds to a draw from the observed finite set.
The coefficients of `(a*x + z + b/x)^n` give the differences in correct
count, where `a,b` are discordant counts and `z` comprises equal outcomes.
The algorithm computes integers, not a random or normal approximation.

| Joint table (both / KNN-only / logistic-only / neither) | KNN ahead | Tie | Logistic ahead |
| --- | ---: | ---: | ---: |
| Actual: 527 / 6 / 3 / 4 | 79.983772% | 8.302837% | 11.713391% |
| Maximum overlap: 530 / 3 / 0 / 7 | 95.062763% | 4.937237% | 0% |
| Minimum overlap: 523 / 10 / 7 / 0 | 72.825479% | 7.518826% | 19.655696% |

The latter two are feasible **hypothetical** pairs with identical
marginal accuracies (533/540 and 530/540), not actual alternative
classifiers. They illustrate why aggregate accuracy alone cannot
determine paired sensitivity. These percentages describe a stipulated
empirical resampling scheme; they are not a p-value, a confidence
interval, population probability or a statement that one model is
statistically superior. They do not capture training variation,
dependence between examples, or dataset shift.

## Reproduce or use on your own paired binary outcomes

```sh
# Python 3.12.16, scikit-learn 1.8.0, NumPy 2.3.5
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python digits_paired_accuracy.py
python -m unittest test_paired_accuracy -v
```

The frozen observation includes exact integer outcome counts as decimal
strings. The offline tests enumerate every labelled ordered resample
for every possible small discordance table (1–5 cases), verify the
reported large counts and fingerprints, and check the same-marginal
counterfactuals. The native replay actually trains the two classifiers.

Provide a trusted local JSON object with four paired counts (one common
test row for both models, total 1–1,000):

```json
{"both_correct":527,"a_only":6,"b_only":3,"both_wrong":4}
```

```sh
python paired_accuracy.py counts.json
```

The tool does not infer joint counts from separate aggregate reports.
It does not verify the underlying task IDs and does not access a model API.
