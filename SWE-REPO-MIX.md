# A fixed SWE-bench roster under different repository weights

The same observed task outcomes can produce different leaders without
any change in models, submissions, or per-instance results. This is a
conditional sensitivity analysis, **not a new model evaluation**.

We selected the ten highest reported percentages on the Verified
board at this pinned site snapshot, ordering ties by folder name.
The official source files belong to
[SWE-bench's website](https://github.com/SWE-bench/swe-bench.github.io/tree/bf609ce26243e892a1b349956c4ff7e08b7d989b)
and
[experiments](https://github.com/SWE-bench/experiments/tree/40f164d5b8f1d249bf95a6df8b74b577fd8e519d).
This is a fixed archived roster (the source board contains 180 entries),
not a current leaderboard or a claim that every entry was verified.
Different entries use different agents, configurations, and evaluation
environments; these data alone cannot establish model superiority.

Seven legacy aggregate reports and three explicit per-instance maps
were available for the selected entries. The three explicit maps share
the same 500 instance IDs; all seven resolved lists are unique subsets
of those IDs and their per-repository counts agree with the published
breakdowns. For all ten, observed resolved counts agree exactly with
the published percentages. We compared reported resolved membership;
a non-resolved ID does not prove a particular failure cause.

## What changes when only the task mix changes?

Django accounts for 231 of the 500 recorded instances (46.2%).
All other repository counts are held in their original relative
proportions; only Django's weight is varied. For each submission
calculate `(1-w) * rate_on_other_repos + w * rate_on_django`,
with exact rational arithmetic. No outcomes are changed.
The mathematically exact leader regions within this ten-entry cohort are:

![Two aligned views of the same weight sweep, from 0–100% and zoomed to 35–52%; transitions are ties at 39.174675% and 46.2%.](docs/swe-repo-mix.svg)

Regenerate the figure with `python swe_repo_mix_figure.py swe-repo-mix-observed.json > docs/swe-repo-mix.svg`.

| Django share | Leading reported submission |
| --- | --- |
| 0% to 39.174675%, interior | Trae + Doubao Seed Code |
| 39.174675% to 46.2%, interior | Live-SWE-agent + Claude Opus 4.5 |
| 46.2% to 100%, interior | Sonar Foundation Agent + Claude Opus 4.5 |

The first exact transition is `693/1769`, and the second is
`231/500` (the observed share). At the observed share, the two
Claude Opus submissions tie at 396/500 (79.2%). At 100% another
submission ties with Sonar; the [observed JSON](swe-repo-mix-observed.json)
retains every boundary winner rather than forcing a strict order.
Holding equal weight for each of the 12 repositories instead puts
Trae first in this cohort at approximately 77.983%; that alternative
heavily upweights small repositories and is not presented as a
fairer replacement for the official metric.

All 12 leave-one-repository-out variants were cross-checked against
independent instance-set intersections. Omitting Django leaves 269
instances, where Trae is the sole leader at 212/269. Other omissions
can resolve the original tie in either direction. This illustrates
sensitivity to a deployment task mix, not statistical confidence or
an instruction to select a favorable subset. Prior related analyses
include [paired significance](https://github.com/SWE-bench/SWE-bench/issues/621)
and [random split stability](https://github.com/SWE-bench/SWE-bench/issues/623).
The constrained group-weight sweep here is an additional descriptive
counterfactual, not a claim to invent sensitivity analysis.

## Control: keep Django at 46.2%

The original tie does not require changing Django's weight to break.
In the same pinned experiment snapshot, the published group counts
for Live and Sonar are respectively 11/22 and 12/22 on Astropy,
and 7/8 and 5/8 on Requests. Keep all other weights fixed and transfer
exactly `t` of unit weight from Astropy to Requests. The Live-minus-Sonar
gap is then `t * (1/22 + 2/8) = 13*t/44`.

| Transfer from Astropy to Requests | Live score (unit fraction) | Sonar score (unit fraction) | Sole leader in fixed roster |
| --- | --- | --- | --- |
| -0.05 percentage points | 12669/16000 | 27877/35200 | Sonar |
| 0 | 99/125 | 99/125 | Tie |
| +0.05 percentage points | 507/640 | 139399/176000 | Live |

Both nonzero gaps have magnitude `13/88000`. No other member of this
ten-entry roster can overtake them: the highest other baseline score
is 394/500, and transferring this amount of weight changes any
unit score by at most 1/2000, giving an upper bound of 1577/2000
(78.85%). Both tied entries stay above that bound. All weights remain
nonnegative, sum to one, and Django's weight is unchanged.

The table was recomputed from the pinned
[Live breakdown](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251215_livesweagent_claude-opus-4-5/results/resolved_by_repo.json)
and
[Sonar breakdown](https://github.com/SWE-bench/experiments/blob/40f164d5b8f1d249bf95a6df8b74b577fd8e519d/evaluation/verified/20251205_sonar-foundation-agent_claude-opus-4-5/results/resolved_by_repo.json)
using exact rational weights and the pinned board. Sum each group's
resolved/total rate times its adjusted weight. The two source count
totals were checked against the board (396/500 each); the upper bound
uses the other eight exact reported percentages. This is fractional
reweighting of a fixed roster, not swapping whole benchmark tasks,
rerunning agents, or assessing statistical significance.

## Reproduce from public snapshots

Obtain the pinned website's `data/leaderboards.json` as `board.json`
(SHA-256 `83cd949a9582f4dd68b0a07148cd86ff0eae6a05b0f2d2298a8f3717baf89d2d`).
The adapter reads only that file and the ten selected folders'
`results/results.json` with `results/resolved_by_repo.json`, or
`per_instance_details.json`, from the pinned experiments checkout.

For example, after locally cloning the pinned experiments repository
with `--no-checkout --filter=blob:none`, generate a sparse-checkout
list from the published roster in the RankLineage checkout:

```sh
python -c 'from swe_repo_mix import select_roster,read_json; [print("/evaluation/verified/"+n+"/"+f) for n,_ in select_roster(read_json("board.json",32000000)) for f in ("results/results.json","results/resolved_by_repo.json","per_instance_details.json")]' > paths.txt
git -C experiments sparse-checkout set --no-cone --stdin < paths.txt
git -C experiments checkout --detach 40f164d5b8f1d249bf95a6df8b74b577fd8e519d
python swe_repo_mix.py board.json experiments | diff -u swe-repo-mix-observed.json -
python -m unittest -q
```

No model, task execution, task text, patches, or trajectories are
needed. Only the locally generated aggregate report is kept in this
repository. The script refuses mismatched explicit universes,
missing or foreign IDs, duplicate records, or inconsistent group
counts and board scores. It does not establish that all submissions
were actually run in a comparable harness or on this canonical
universe; it checks the **available reported records**.
