# Reuse the common exact rank-AP contribution

Each score block with only positives contributes the same rational sum to
the lower and upper rank-average-precision bounds. Compute it once. A
perfectly ranked positive prefix contributes exactly its positive count;
a mixed block following a perfect prefix contributes exactly its positive
count to the upper bound. All other rational terms retain the order-aware
formula. No rounding or threshold-AP substitution is introduced.

Compared with `14f85c3`, four synthetic rosters of 4,096 rows each gave
identical full receipts. Ten alternating runs on local Python 3.12:

| Roster | Previous median | New median |
| --- | ---: | ---: |
| 2,048 positives ranked before 2,048 negatives | 19.45 ms | 6.08 ms |
| All positives, 31 score groups | 27.11 ms | 5.38 ms |
| Unique scores with alternating relevance | 26.49 ms | 19.29 ms |
| 31 mixed score groups | 42.21 ms | 37.44 ms |

These entire function timings include roster validation. They are local
measurements, not guaranteed speedups. A common-denominator experiment
using LCM of every rank was slower on multiple workloads and was
discarded rather than published as the algorithm.

The exhaustive 1,302 short-roster ordering oracle and added large
rosters independently sort relevance inside each score tie, then sum
exact rank terms. On actual sklearn 1.8.0 / NumPy 2.3.5 digits KNN
votes, all 50 independent rank-bound checks pass; immediate baseline
and optimized replay produce identical results in the same environment.
A separately frozen vote hash can differ at equal-distance neighbor
boundaries; CI requires the independent actual-roster checks rather
than claiming native neighbor selection is invariant.

```sh
python -B -m unittest test_average_precision_ties
python -B digits_average_precision_ties.py
```
