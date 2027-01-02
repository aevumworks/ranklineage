# Exact task-roster sensitivity: what if one entire stage is omitted?

The existing [PlayBench example](REFERENCE.md#reproduced-public-case-rsigames-playbench)
studies revision lineage, paired start resampling and continuous stage weights.
A different question is whether the reported ordering depends on the inclusion
of a particular task. This diagnostic removes the same whole stage from every
model, retaining equal weights across the remaining stages.

We independently replayed the [public CSV](https://github.com/Coolnextai/RSIGames-PlayBench/blob/ae25d399e45047148760efc09e0e602e79066aa4/benchmarks/smb1-three-stage/runs.csv)
and [published description](https://github.com/Coolnextai/RSIGames-PlayBench/blob/ae25d399e45047148760efc09e0e602e79066aa4/benchmarks/smb1-three-stage/README.en.md).
There are 360 rows, including 90 baseline evaluation and 90 frozen blind
rows. Joining by model, stage, episode and warmup ticks gives 90 matched
pairs: 71 increases, one tie, 18 decreases. No training row enters this
comparison. Using two times the average stage score preserves the report's
display convention; all ranks compare exact rational values before rounding.

| Stage omitted | Astra rank | Astra score | Top model | Top score |
| --- | ---: | ---: | --- | ---: |
| None | 1 | 41.88 | GPT-6.3 Astra | 41.88 |
| 1-1 | 1 | 47.90 | GPT-6.3 Astra | 47.90 |
| 2-1 | 1 | 48.45 | GPT-6.3 Astra | 48.45 |
| 1-4 | 6 | 29.31 | Qwen4 Max | 41.98 |

On stage 2-1, Astra's average change was −2.84 even though two of the
three starts improved. This distinguishes a mean from the frequency of
improvement. The complete three-stage ordering is unchanged. This is not
a leaderboard correction or a claim about general model quality. The
baseline player and the frozen retest player differ; these paired score
differences do not identify the causal effect of the learned rules.

## Reproduce without installing packages

```sh
curl -fL https://raw.githubusercontent.com/Coolnextai/RSIGames-PlayBench/ae25d399e45047148760efc09e0e602e79066aa4/benchmarks/smb1-three-stage/runs.csv -o runs.csv
python -S -B stage_roster_receipt.py runs.csv --require-sha256 106fd41a487d2fba2033a343346bfb498967aba4faca6d1deb14caea7207a0f8 --before evaluation --after blind --scale 2
python -S -B playbench_stage_roster_oracle.py runs.csv playbench-stage-roster-observed.json
python -S -B -m unittest test_stage_roster_receipt
```

The independent oracle uses direct integer-cent sums, checking all 40
stage-panel score/rank cells and 30 paired stage summaries against the
[observed receipt](playbench-stage-roster-observed.json). Source data
are not redistributed. No game, model API or emulator ran.

For compatible panels, provide a byte-pinned CSV with model, stage,
phase, episode, warmup_ticks and nonnegative decimal score. Phase labels
and positive rational display scale are explicit. The receipt refuses
missing or duplicated identities and mismatching stage/start designs;
episode IDs must align across models for a stage, and starts must be
distinct. Stage sizes may differ between stages; equal stage weighting
is not pooled episode weighting. Ties retain competition ranks. Output
contains exact fraction strings and excluded stage identities. Exit 0
means the audit was computed, not that rankings were robust; exit 2
means unavailable. This does not estimate a sampling interval or
prove performance on unseen tasks.
