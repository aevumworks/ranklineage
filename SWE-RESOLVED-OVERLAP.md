# Equal resolved counts are not identical outcomes

This small adapter compares aggregate membership of two explicit result
reports from the same declared evaluation scope. It does not infer a
test universe from the resolved lists, compare benchmark environments,
or rerun any task. It never emits instance IDs.

## Public SWE-bench report example

The [official experiments repository](https://github.com/SWE-bench/experiments)
records public submissions; this study pins commit
`40f164d5b8f1d249bf95a6df8b74b577fd8e519d`. From the lexicographically
last 12 tracked `evaluation/verified/*/results/results.json` paths
at that commit, all 12 reports had unique IDs within each of the three
reported lists (resolved, no_generation, no_logs) and disjoint lists
within each report. There was exactly one pair with equal resolved
counts. These are a selected set of available result files, not all
submissions or the live leaderboard.

- [Left report](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251205_sonar-foundation-agent_claude-opus-4-5/results/results.json)
- [Right report](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251215_livesweagent_claude-opus-4-5/results/results.json)

SHA-256 of the result files:
`6cb862304137d5ce17a2c260cecac17c54cd668e0f9ee4ab44d5a294726562e9`
and `c9f7caf40ec323e41d23e6e67d7b0edba48ae5e2f980f6f14e2932a6a49c4a8b`.

| Observed measure | Count |
| --- | ---: |
| Resolved left / right | 396 / 396 |
| Both resolved | 378 |
| Left only / right only | 18 / 18 |
| Resolved membership differences | 36 |
| Resolved union | 414 |
| no_generation left / right | 0 / 4 |
| no_logs left / right | 0 / 1 |

Jaccard overlap of the resolved sets is exactly 21/23. The independent
membership enumeration over the observed union agreed with the set
calculation. Importantly, identical totals cannot establish that the
same instances succeeded or that missing-observation categories agreed.

This is a descriptive comparison of **reported outcomes**. The
equal-count pair was selected within the defined cohort; it is not an
estimate of a typical disagreement or a comparison of model quality.
No conclusions follow about how to route tasks, improve a score, or
combine systems in practice. Different submissions may use different
agents, configurations, or evaluation environments. The reports do
not supply the entire canonical universe, so an ID absent from both
resolved lists is not counted as a particular failed instance.

Related [benchmark comparability discussion](https://github.com/SWE-bench/experiments/issues/462)
uses per-instance membership for paired statistical testing. This
example is narrower: an exact count and identity audit, not a new
statistical or benchmarking method.

## Reproduce

Save the two pinned result reports as left.json and right.json.

```sh
python resolved_overlap.py left.json right.json
python -m unittest -q
```

The adapter accepts only the three list fields shown above, refuses
duplicates, intersecting categories or malformed IDs, limits each file
to 1 MiB, and reports set cardinalities and exact overlap only. Exit 0
means a valid comparison, not that the outcomes agree. Independently
establish that both reports represent the intended comparable cohort.
No benchmark task text, patches or trajectories are downloaded or
redistributed by this adapter.
