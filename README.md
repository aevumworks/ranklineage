# RankLineage

**The leaderboard winner changed. Did the runs, the formula, or the roster change?**
RankLineage compares two compatible CSV snapshots offline. It keeps raw run
auditing separate from rank comparisons, uses exact rational stage means,
and reports ties rather than breaking them by name.

- Hold the roster fixed to shared models, then run a 2×2 comparison of
  old/new rows and harmonic/arithmetic aggregation.
- Add or remove models only after inspecting fixed-roster results. Formula
  and roster can interact; the changes are not additive causal shares.
- Compare balanced stage/start cells. Refuse incompatible designs rather
  than silently discarding unmatched episodes. Treat display scaling as
  distinct from rank; a strictly increasing transform does not change order.
- For small grids, check all common leave-one-start-per-stage subsets.
  These counts are sensitivity to start selection, not confidence intervals.

## Run locally

Python 3.10+, standard library only:

```sh
python3 -B -m unittest -v
python3 -B rankdiff.py OLD.csv NEW.csv --phase blind
```

CSV uses `model,stage,phase,episode,warmup_ticks,score` plus optional
metadata columns. A run is keyed by (model, stage, phase, episode).
The chosen phase must have exactly one score per stage/start/model and
the same full design between files. The harmonic zero convention is
a zero aggregate if any stage mean is zero. Metadata edits are counted
separately from numeric score changes. It does not compare arbitrary
benchmark formats or rerun a game/model.

## Reproduced public case: RSIGames-PlayBench

Two pinned source files, not redistributed here:
[older runs](https://github.com/Coolnextai/RSIGames-PlayBench/blob/dc7ac3cc35287b686eed467d77c6e958043ed73c/benchmarks/smb1-three-stage/runs.csv)
and
[newer runs](https://github.com/Coolnextai/RSIGames-PlayBench/blob/c8396f17acec5421723a5c16b2732e80e068c7c0/benchmarks/smb1-three-stage/runs.csv).
Git blob hashes: `067588cb6f5da6cceedab891e20c8a4c2214c660` and
`2ea2ce89508242465f4799db065a7da48eb03af5`. Save raw files as OLD.csv and
NEW.csv and compare the output to [playbench-observed.json](playbench-observed.json).
The source formula is harmonic plus monotonic display scaling in the
[older score script](https://github.com/Coolnextai/RSIGames-PlayBench/blob/dc7ac3cc35287b686eed467d77c6e958043ed73c/benchmarks/smb1-three-stage/score.py#L59-L65)
and twice the arithmetic mean in the
[newer score script](https://github.com/Coolnextai/RSIGames-PlayBench/blob/c8396f17acec5421723a5c16b2732e80e068c7c0/benchmarks/smb1-three-stage/score.py#L59-L65).
The tool compares order, not display scores.

All 324 preexisting rows were unchanged; 36 rows were added by one
new entrant. Ranking uses the blind phase only. Among the original
nine models, formula alone reverses four of 36 pairs, and the winner
changes from MiniMax M4 to Qwen4 Max. Adding Astra under the old rule
does not change the full-roster winner; adding it under the new rule
does. The original MiniMax/Qwen reversal survives only 12 of 27 matched
omissions. These are results on two pinned snapshots of one benchmark,
not a verdict on model quality, maintainers' intent, or live leaderboards.

Related work includes [Vote’n’Rank](https://aclanthology.org/2023.eacl-main.48/)
on aggregation rules and new entrants, and [challengeR](https://github.com/wiesenfa/challengeR)
on robustness and resampling. This project focuses on auditing a particular
**revision** by accounting for input-row lineage and replaying matched
counterfactuals. It does not claim that aggregation sensitivity itself is new.
