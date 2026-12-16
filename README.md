# RankLineage

**The leaderboard winner changed. Did the runs, the formula, or the roster change?**
RankLineage compares pinned leaderboard snapshots offline. It keeps raw run
auditing separate from rank comparisons, uses exact rational stage means,
and reports ties rather than breaking them by name.

## Try it offline

From a fresh checkout, use Python 3.10+ (standard library only; on Windows,
replace `python3` with `py -3`). No downloads or model calls are needed.

```sh
python3 -B rankdiff.py examples/old.csv examples/new.csv
```

In this **synthetic** example, [A scores 1 and 9, B scores 4 and 4](examples/old.csv).
The [second file](examples/new.csv) adds C with 2 and 10. Check `rows`: you
should see `unchanged: 4`, `added: 2`, `score_changes: 0`. Under `counterfactuals`:

| Rule on the new file | Same entrants (`matched_winners`) | All entrants (`full_winners`) |
| --- | --- | --- |
| `new_harmonic` | B | B |
| `new_arithmetic` | A | C |

Changing the formula alone moves A ahead of B. C takes the lead only
under arithmetic scoring. No original run got better. With one start per
stage, there is no leave-one-out check (`matched_omissions: null`).

## How to read the comparison

- Hold the roster fixed to shared models, then run a 2×2 comparison of
  old/new rows and harmonic/arithmetic aggregation.
- Add or remove models only after inspecting fixed-roster results. Formula
  and roster can interact; the changes are not additive causal shares.
- Compare balanced stage/start cells. Refuse incompatible designs rather
  than silently discarding unmatched episodes. Treat display scaling as
  distinct from rank; a strictly increasing transform does not change order.
- For small grids, check all common leave-one-start-per-stage subsets.
  These counts are sensitivity to start selection, not confidence intervals.

## Compare your own snapshots

Copy the two examples, replace their rows with your runs, and pass the
actual filenames in older, newer order. Higher scores must be better.

```sh
python3 -B rankdiff.py OLD.csv NEW.csv --phase blind
python3 -B -m unittest -v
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

## Reproduced public case: ClickBench Cold Run

This separate adapter uses two pinned
[older](https://github.com/ClickHouse/ClickBench/blob/d6d1d0d23f04c953ddf77d943abb484e22cada49/data.generated.js)
and [newer](https://github.com/ClickHouse/ClickBench/blob/4c59db1af231d988da19bd57cc11f5cac8d5f0ea/data.generated.js)
public snapshots. It selects an explicitly narrow cohort: PostgreSQL-compatible,
single node, c6a.4xlarge CPU, untuned, and cold results available.
All categories are allowed, including **enthusiast**, which the default
website view hides; do not interpret these winners as default-site winners.
Using only the default-visible categories on the same hardware slice leaves
19 systems: on the new snapshot CedarDB wins under either rule. This is
still a restricted Cold Run, not every default setting of the full site.
It does not compare all database families or reproduce the current live
leaderboard. The source assets are inputs, not redistributed data.

```sh
curl -fL https://raw.githubusercontent.com/ClickHouse/ClickBench/d6d1d0d23f04c953ddf77d943abb484e22cada49/data.generated.js -o old-click.js
curl -fL https://raw.githubusercontent.com/ClickHouse/ClickBench/4c59db1af231d988da19bd57cc11f5cac8d5f0ea/data.generated.js -o new-click.js
python3 -B clickbench_report.py old-click.js new-click.js | diff -u clickbench-observed.json -
```

The new rule [adds startup to cold results](https://github.com/ClickHouse/ClickBench/commit/edc7a0cf5f8b9076d566fdb2c10b191736421ee0)
when measured, [except when already included](https://github.com/ClickHouse/ClickBench/commit/fb11c49d8a5673fb4129a1dd4af7902e1c22c541).
Cold observations are the first timing per query. The published per-query
baseline and geometric mean preserve rank equivalence to comparing exact
products of adjusted times plus 0.01 when every system uses the same
queries. The report ranks lower as better and does not approximate a tie
with an arbitrary decimal cutoff. Missing startup and measured zero startup
are not the same evidence. Query names and source commit/format matter;
the adapter does not run SQL, install databases or benchmark hardware.

With the original 31 entrants held fixed, pgrust wins on both snapshots
under the old rule; elosdb wins both under the new rule. Formula changes
reverse 118 pairs on the old snapshot and 94 on the new one. Data and
metadata changes reverse 13 pairs under the old rule and 61 under the new
one. The new entrant pg_lamina places eighth under the old rule and
second under the new rule in the full 32-system snapshot. Both winners
persist when restricting to the 20 systems with a positive startup
adjustment in both inputs. The four
shared-roster winners survive each of 43 single-query omissions. But on
the full new roster under the new rule, separately omitting Q33 or Q34
(zero-based query labels) changes the winner to pg_lamina. This is a
sensitivity check, not a confidence interval or permission to remove queries.

The disjoint pair signature lists all four order relations (including ties)
for each pair in the shared roster. Separate formula and data contrasts
can overlap: a pair moving on both axes is one pair, not two. Both winners persist when restricting to the 20 systems with a positive startup adjustment in both inputs. The four
replays establish counterfactual order **under these observed snapshots and
formulas**, not a causal claim about how an operator chose them.
