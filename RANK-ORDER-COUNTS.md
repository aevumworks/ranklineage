# Exact ranking change counts without an enormous pair list

When a leaderboard contains many models, enumerating every pair can
take much more time and memory than computing the overall change.
RankLineage now offers a separate exact count-only mode:

```sh
python -S -B rankdiff.py examples/old.csv examples/new.csv --counts-only
```

It retains the normal matched roster, winners, snapshot comparisons and
four counterfactual contrasts. Each contrast instead returns
`eligible_pairs`, `reversal_count`, `ties_formed_count` and
`ties_broken_count`. The output declares `contrast_mode: counts-only`.
It does not enumerate affected pair IDs and does not perform the
pair-specific matched-omission analysis (`matched_omissions: null`).
The default command and its detailed pair-list format are unchanged.

## Algorithm

Sort common-model pairs by their old score and coordinate-compress the
new exact scores. For each equal-old-score group, count strictly greater
previous new scores using a Fenwick tree before inserting the current
group. This counts strict reversals, never old or new ties. Separate
frequency counts for old, new and jointly tied pairs identify formed
and broken ties. The pair counting step uses O(n log n) time and O(n)
additional storage instead of enumerating O(n²) pairs. It does not
approximate scores or use floating-point ranking.

## Actual local benchmark

```sh
python -S -B rank_order_counts_benchmark.py
python -S -B -m unittest test_rank_order_counts
```

The fictional comparisons use exact fractional scores with ties. Each
method is measured three times; the separate tracemalloc peak measures
additional Python allocations inside the method, including temporary
enumerated pairs (not process RSS or input table storage).

| Models | Existing enumeration | Counts only | Peak traced allocation |
|---:|---:|---:|---:|
| 400 | 0.17965 s | 0.004869 s | 3,304,336 → 70,912 bytes |
| 1,000 | 2.019513 s | 0.01664 s | 20,375,176 → 104,200 bytes |

The two methods returned exactly the same counts. In the 1,000-model
case the measured median was about 121× faster with approximately 99.49%
lower peak traced allocation. This is a local Python 3.12.16 benchmark,
not a guaranteed end-to-end speedup or hardware-independent claim.
Compare only when pair identities are unnecessary.

The independent tests cover all 7,381 score assignments for two
rankings of up to four items (three possible score levels), 200
deterministic fractional mixed-roster cases, a 20,000-model reversed
order with exactly 199,990,000 reversals, and a CLI compatibility control.

[Raw timing observation](rank-order-counts-observed.json).
