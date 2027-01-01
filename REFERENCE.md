# RankLineage

**ONNX deployment QA:** [Try captured real pool/attention outputs](OPERATOR-RECEIPTS-DEMO.md) with Python only, without installing a model runtime.

[![Offline receipts](https://github.com/aevumworks/ranklineage/actions/workflows/offline.yml/badge.svg)](https://github.com/aevumworks/ranklineage/actions/workflows/offline.yml)

**The leaderboard winner changed. Did the runs, the formula, or the roster change?**
RankLineage compares pinned leaderboard snapshots offline. It keeps raw run
auditing separate from rank comparisons, uses exact rational stage means,
and reports ties rather than breaking them by name.

[SWE-bench case study: the same results, different repository-weight leaders](SWE-REPO-MIX.md).

[Business-day rolling windows](BUSINESS-WINDOW-RECEIPT.md): exact integer acceptance of both inclusive endpoints in increasing or decreasing date order.
[Strict merge-tree cuts](THRESHOLD-TREE-RECEIPT.md): detect cluster membership that violates an approved distance threshold even when cluster counts look plausible.
[Sparse threshold sweep receipt](SPARSE-THRESHOLD-SWEEP-RECEIPT.md): verify the original score source and every threshold before trusting F1 selection.

**Statistical QA:** [Run three real captured failure studies](STATISTICAL-EVIDENCE-TRIAL.md)
with a single Python-only command. It checks grouped aggregation, extreme-scale
moments and weighted quantiles, without a model or scientific package install.
Also: [Mann–Whitney rank precision and degenerate ties](MANNWHITNEY-RECEIPT.md): independent exact doubled U, tie variance and native two-version replay.


**Sharded selection QA:** [Try a correct final ranking with a wrong local quota](NULLABLE-TOPK-RECEIPT.md#try-the-captured-failure-without-pandas) using Python only.


## Binary segmentation score can reverse a ranking

[Actual MLE-Bench mask grader replay](SALT-MASK-REPLAY.md) independently runs
the pinned upstream `iou_metric` and existing PR #184 on 608 invented binary
mask cases. The baseline disagrees with exact strict rational IoU threshold
scoring in 60 cases and reverses 18 of 1,099 strict within-truth-area rankings;
the existing candidate agrees in every tested case. No leaderboard, real
Kaggle data, or model accuracy claim.
[Execution-mode invariance replay](SALT-RLE-MODE-REPLAY.md): 25 independently specified cases of the actual pinned decoder and grader functions expose 11 changes under Python optimization. Explicit validation retains the intended outcomes in both modes; a separate dependency-free receipt checks admitted result hashes and exception classes.

The [full grader/RLE replay](SALT-RLE-REPLAY.md) separately verifies six
structurally invalid submissions that both the original and existing
candidate accept at full credit. An explicit bounded RLE preflight rejects
them before scoring. For a user-supplied batch try the [Python-only strict RLE score receipt](BINARY-MASK-SCORE.md): independent pinned truth, exact image joins, integer interval scoring without allocating the raster.

[Multioutput R² roster receipt](R2-ROSTER-RECEIPT.md): identical physical predictions can reverse winners when target units or constant conventions change.

[Multilabel IoU roster receipt](JACCARD-ROSTER-RECEIPT.md): the same predictions can reverse winners when empty-sample or pooled/per-sample averaging changes.

[Forecast roster receipt](FORECAST-ROSTER-RECEIPT.md): reject missing/duplicate questions and descending quantile decimals before scoring.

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

## Check dataset split overlap in one command

Try the included synthetic [train](examples/train-features.csv) and
[test](examples/test-features.csv) files with the same standard-library setup:

```sh
python3 -B split_overlap_csv.py examples/train-features.csv examples/test-features.csv --column entity --column amount --decimal-column amount
```

Expected: exit 1, one shared key, train and test row index 0. The label is
not part of the key; the two adjacent integers above 2^53 are not equal.
Exit 1 is the receipt flag, not a crashed process. See
[exact feature overlap](#exact-feature-overlap-can-change-which-model-wins)
for why this can change model rankings. The offline test workflow runs both
quickstarts on Linux and Windows, Python 3.10 and 3.12; optional scikit-learn
replays are separate from the dependency-free suite. The [first hosted run](https://github.com/aevumworks/ranklineage/actions/runs/51988559246) verified all four matrix jobs: 85 passing tests and two explicitly optional skips in each, plus five successful CLI tests without skips.

## Check forecasting labels at the actual fit time

[Temporal fit receipt](TEMPORAL-FIT-RECEIPT.md): 16 real scikit-learn forward
splits on an irregular synthetic time series all retain some unavailable
training labels, even with a ten-row gap. The dependency-free gate checks
independently recorded availability timestamps rather than row order.

```sh
python -S temporal_fit_receipt.py temporal-train.csv temporal-test.csv --fit-cutoff 200
```

Expect exit 1: one label was not yet available at fit time.

## Bind probability scores to class identity before ranking

A model's probability columns may be emitted in a different order from
the evaluator's class roster. Row counts and sums of one do not catch
a class association error. Compare independently approved score
artifacts by literal row ID and class name:

```sh
python -S -B class_probability_receipt.py examples/classes-approved.json examples/classes-reordered.json
```

The fixture changes both column and row order but preserves each
explicit ID/class probability. Expect exit 0, `matches: true`,
`same_class_order: false` and `same_row_order: false`. The two JSON
artifacts declare their own ordered class roster and unique IDs.
This strict standard-library receipt compares exact nonnegative
decimal/fraction strings with an exact row sum of one; it does not
normalize rounded probabilities. It refuses duplicate labels/IDs,
invalid widths, malformed or oversized inputs (8 MiB, 64 classes,
10,000 rows); exits 1 on missing/extra IDs or changed associations,
2 if review is unavailable. Only counts and equality flags are
reported. Use independently trusted class labels and reference scores:
a mislabeled reference or dishonest roster is not authenticated.

**Actual native evaluation:** fixed scikit-learn Digits test set,
540 samples, stratified seed 42, KNN A=3 and B=9. The same predicted
probability values are reordered under four prespecified combinations
and passed as arrays to the ordinary sorted-class log-loss evaluator.
All row sums still agree within floating-point precision.

| Reversed columns passed as original order | A log loss | B log loss | Lower loss |
| --- | ---: | ---: | --- |
| Neither | 0.346817 | 0.247375 | B |
| A only | 35.650023 | 0.247375 | B |
| B only | 0.346817 | 34.956099 | A |
| Both | 35.650023 | 34.956099 | B |

The [actual replay record](digits-class-probability-observed.json)
was reproduced twice on CPython 3.12.16, scikit-learn 1.8.0 and
NumPy 2.3.5 with one BLAS thread. The exact per-label vote fractions
are unchanged when the class roster is correctly reversed; falsely
keeping the original class labels changes 1,102 cells for A and
1,240 for B, affecting all 540 rows. The apparent win for A is an
association error, not a model improvement. This local experiment
uses the bundled Digits data, not an evaluation of a live model API.
Tie handling, numerical values and libraries may vary by runtime.

Run the optional replay with locally installed native dependencies
(listed in the separate CI job):

```sh
python -B digits_class_probability_replay.py
python -B -m unittest test_class_probability_receipt -v
```

#### Repeated probability rows

The shared table decoder now keeps bounded, per-comparison caches of
exact Fraction tokens and validated complete probability rows (512
entries each). Cached values are immutable; every returned row is still
its own independent class-to-value dictionary. Class and row identity,
exact row sum validation, and the public table and report contracts
are unchanged. Unusual non-string inputs follow the original validator.

In one local CPython 3.12 measurement, 10,000 invented rows per table
with 64 classes, sparse repeated half/zero probabilities and reversed
class/row order, complete report bytes matched. Additional traced
Python allocation peak during comparison (inputs already allocated,
not RSS) fell from 94,196,060 to 32,835,952 bytes (about 65% less),
elapsed 30.57 to 2.28 seconds under allocation tracing (about 13.4×).
This is not a claim about arbitrary diverse dense tables or inference
time. To replay both repeated and diverse sparse controls against the
trusted baseline source `512dc36071fe2fe38a0df932d3adf26cc6ab5b86`:

```sh
python -B benchmark_class_probability.py /path/to/baseline/class_probability_receipt.py
```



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

## Same case roster, different task declarations

[Native RSIGames-Play suite declaration receipt](RSIGAMES-SUITE-DECLARATION.md): exact unchanged results and suite/case IDs reverse scores 100/94.375 to 94.375/100 when approved reference actions are swapped. A reset seed change leaves scores unchanged but fails the independent whole-case declaration receipt.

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

### Faster exact matched-omission counts

The original matched-omission comparison evaluated both ranking rules
from scratch for every Cartesian selection of omitted starts. The
current implementation caches the exact stage mean and reciprocal for
each possible omission, only for models belonging to the reported
formula reversals. Arithmetic totals share a divisor; positive harmonic
scores share a numerator, so comparing the reciprocal totals in reverse
order preserves their exact ordering. Zero stages still give harmonic
score zero. The existing 10,000-subset bound and all tie semantics stay
unchanged.

```sh
python -S -B omission_support_benchmark.py
```

A local synthetic experiment with 12 models, four stages, eight starts
and 4,096 matched omissions gave identical complete previous/current
reports and reduced one observed end-to-end run from 7.386 to 0.456
seconds. The dependency-free benchmark separately compared direct
reranking with cached comparisons on another deterministic fixture:
6.456 to 0.287 seconds with identical exact support counts for both
reversal pairs. Timing varies by machine; these are not model-accuracy
or speed guarantees. The independent test checks direct Fraction
ranking, including zero-stage and tie controls, across 576 subsets.

## Exact paired start-resampling sensitivity

The three-stage snapshot above contains three blind starts per stage.
As a separate empirical sensitivity check, draw three starts **with
replacement** within each stage, applying the same start choices to
every model and both formulas. This gives 19,683 ordered resamples.
The implementation evaluates 1,000 distinct multisets with exact
multinomial weights and rational scores; it retains ties as winner
sets. An independent enumeration of all ordered samples reproduced
all four winner-set distributions.

```sh
python paired_resample.py OLD.csv NEW.csv --phase blind | diff -u paired-resample-observed.json -
```

The pinned input files are the older and newer RSIGames-PlayBench
snapshots linked above. The tool refuses changed shared scores or
unbalanced designs for this formula-only comparison. A small-grid
work budget prevents accidental unbounded enumeration.

| Shared roster held fixed | Most frequent winner | Exact resample count |
| --- | --- | ---: |
| Harmonic | MiniMax M4 | 16,848 / 19,683 |
| Arithmetic | Qwen4 Max | 10,443 / 19,683 |

The winner sets differ between formulas in 10,666 of the 19,683
paired resamples on the fixed roster (12,885 on the full new roster).
This is a conditional empirical resampling calculation on a tiny
published dataset, not a confidence interval, a probability that a
model is superior, a ranking of the live leaderboard, or a claim
about unobserved starts. As with established resampling methods in
[challengeR](https://github.com/wiesenfa/challengeR), the result is
sensitive to the chosen design and weighting. No run data was changed
or added.

## Exact conditional rank intervals, independent versus aligned starts

The [pinned newer PlayBench score helper](https://github.com/Coolnextai/RSIGames-PlayBench/blob/c8396f17acec5421723a5c16b2732e80e068c7c0/benchmarks/smb1-three-stage/score.py) uses 5,000 independent bootstrap draws for 90% rank intervals. We ran its actual helper offline on the published 360 rows, then on exactly the same rows in reverse CSV order (same identities, scores, and warmups). The fixed-seed simulation's interval for Kimi K3.1 Pro changes from [4, 9] to [5, 9]; seed 43 also gives [5, 9]. This is ordinary finite Monte Carlo sensitivity, not evidence that the original data were changed or a benchmark defect.

The new exact receipt computes both designs without random sampling. Each model has 19,683 equally weighted ordered resamples. For the independent design, convolve score-sum mass functions and, for each possible focal score, count the independent Bernoulli events `other score > focal score`. The integer rank counts sum to 19,683^10 exactly. The paired design uses the same warmup selections across models, preserving alignment; multinomial weights represent all 19,683 shared ordered draws. Both use exact rational score arithmetic, equal stage weighting and competition ranks (ties are not arbitrarily broken).

For the published data, exact independent intervals are invariant to row permutation. Kimi's interval is [5, 9]. One interval differs between the two explicit designs: Gemini 4 Carbon is [3, 7] independent and [3, 6] aligned. These are **conditional empirical resampling quantiles**, not population-confidence intervals or evidence of general model superiority. The dependence design must be chosen based on the experimental question; neither is presented as the uniquely correct one.

```sh
curl -fL https://raw.githubusercontent.com/Coolnextai/RSIGames-PlayBench/c8396f17acec5421723a5c16b2732e80e068c7c0/benchmarks/smb1-three-stage/runs.csv -o runs.csv
curl -fL https://raw.githubusercontent.com/Coolnextai/RSIGames-PlayBench/c8396f17acec5421723a5c16b2732e80e068c7c0/benchmarks/smb1-three-stage/score.py -o score.py
python -B exact_rank_intervals.py runs.csv
python -B playbench_rank_interval_replay.py score.py runs.csv
```

An independent full-grid oracle additionally enumerates all 19,683 ordered draws separately for each model and all 512 subsets of the nine opponents at each possible focal sum. It evaluates the paired ranks through all ordered shared draws rather than weighted multisets. All 200 integer rank-mass counts agree with the primary implementation, not only the reported quantiles ([oracle output](playbench-rank-oracle-observed.json)).

```sh
python -S -B playbench_rank_interval_oracle.py runs.csv exact-rank-intervals-observed.json
```

The [exact integer mass record](exact-rank-intervals-observed.json) and [actual upstream helper replay](playbench-rank-interval-observed.json) are published. The latter verifies exact source/input SHA-256 before running the pinned helper in disposable space. Tests compare exact counts against exhaustive independent and aligned small-grid enumerations, including ties and unequal stage sizes. No game or model is run; source datasets are not redistributed.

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

## Reproduced public case: LexGLUE README correction

The medium-model results table in the [upstream correction](https://github.com/coastalcph/lex-glue/commit/974d725c647d3ac5c3e6fcf5eb674c979ae1f1ea)
swapped SCOTUS and EUR-LEX score cells for seven full-coverage models. This
adapter extracts the **first displayed F1** value (micro-F1) in each cell;
it uses the single reported CaseHOLD value. It compares the correction
with its [parent](https://github.com/coastalcph/lex-glue/commit/9ee7b728f7eb0f7f9897ebee2b5163c831a606bc)
and includes a [later unchanged-table control](https://github.com/coastalcph/lex-glue/commit/d640bfcf7bd11e1034b5aa85c03f3d6b7b17ef6c).

    curl -fL https://raw.githubusercontent.com/coastalcph/lex-glue/9ee7b728f7eb0f7f9897ebee2b5163c831a606bc/README.md -o lexglue-before.md
    curl -fL https://raw.githubusercontent.com/coastalcph/lex-glue/974d725c647d3ac5c3e6fcf5eb674c979ae1f1ea/README.md -o lexglue-corrected.md
    curl -fL https://raw.githubusercontent.com/coastalcph/lex-glue/d640bfcf7bd11e1034b5aa85c03f3d6b7b17ef6c/README.md -o lexglue-later.md
    python3 -B lexglue_report.py lexglue-before.md lexglue-corrected.md lexglue-later.md | diff -u lexglue-observed.json -

The adapter checks both the README SHA-256 and Git blob ID. It recovers the
six rows with missing opening HTML tags in the pinned correction and
validates the whole scoped table. For direct inspection with RankLineage,
add `--csv-dir PATH` (an existing directory). This writes one CSV per source;
compare any pair using `python3 -B rankdiff.py OLD.csv NEW.csv --phase micro-f1`.
The episode and warmup columns are interface placeholders, not run metadata.

**14 of 49** matched cells changed; **0 of 49** changed in the later
control. The swap preserves each model's multiset of task scores. With all
seven task weights equal, arithmetic, harmonic and geometric each retain
their original ranking, with **0 of 21** pair reversals and no tie changes
for each method. Legal-BERT stays first in this matched cohort.

| Task or choice | Before | Corrected and later |
| --- | --- | --- |
| SCOTUS, seven complete rows | DeBERTa and Legal-BERT (tie) | CaseLaw-BERT |
| EUR-LEX, seven complete rows | CaseLaw-BERT | DeBERTa and Legal-BERT (tie) |

Each task has **11 strict reversals out of 21** comparable pairs, plus
one tie change (broken for SCOTUS, formed for EUR-LEX). Ties are based on
the published one-decimal scores, not estimates of unrounded scores.
The eighth row, TFIDF+SVM, has no CaseHOLD score and is excluded from the
balanced aggregates. When included where it has data, it remains the
SCOTUS leader at 78.2, and the EUR-LEX leaders are unchanged from the table
above. The SCOTUS switch is therefore a **seven-model cohort** result, not
a change in the best reported SCOTUS row.

Under an exact weighted arithmetic replay, giving SCOTUS more weight
while keeping each other task at weight 1 yields a stable Legal-BERT
recommendation before the correction. Afterward, its lead ties
CaseLaw-BERT at SCOTUS weight 15 and switches above 15. This is sensitivity
to a chosen rule, not a recommended task weight.

Unlike the ClickBench case, the effect here comes from task attribution
under fixed rows and fixed scoring, not from startup accounting or a
formula/roster revision. The scope is historical README results, not
benchmark instances or rerun predictions, and no input tables are vendored.
These findings are not a general model comparison or legal advice.

### Are the displayed ties robust to rounding?

The [rounding sensitivity replay](lexglue_rounding.py) uses the same two
pinned READMEs and complete seven-model cohort:

```sh
python lexglue_rounding.py lexglue-before.md lexglue-corrected.md | diff -u lexglue-rounding-observed.json -
```

As a **conditional measurement model**, allow every displayed one-decimal
score to vary independently over a closed ±0.05 percentage-point interval
(clipped to 0–100). No unrounded source scores or actual rounding protocol
are available; the closed intervals are conservative, not confidence
intervals or claims about the experimental uncertainty. Since each
aggregation is monotone in its nonnegative inputs, evaluating all lower
and upper endpoints bounds each model's aggregate exactly. For the
geometric mean, compare products on the common task count without roots.

A pair has a guaranteed strict order only if one lower bound is greater
than the other upper bound. Equality/touching intervals do not prove a
strict order. A possible winner may tie: its upper bound must meet or exceed
all competitors' lower bounds. A guaranteed unique winner must strictly
exceed every competitor even at its lower bound.

| Common cohort | Strictly ordered pairs before / corrected | Guaranteed strict reversals |
| --- | ---: | ---: |
| SCOTUS | 18 / 20 of 21 | 11 |
| EUR-LEX | 20 / 18 of 21 | 11 |
| All seven tasks, arithmetic/harmonic/geometric (each) | 20 / 20 of 21 | 0 |

Under these assumptions Legal-BERT remains the guaranteed unique aggregate
winner in both snapshots for all three equal-weight formulas, while the
BERT/RoBERTa aggregate order cannot be certified from the displayed
precision. SCOTUS's displayed before-correction tie between DeBERTa and
Legal-BERT is a set of two possible winners, not evidence of an actual
tie; CaseLaw-BERT is the guaranteed unique corrected winner. EUR-LEX
has the reverse pattern. This preserves the 11 strict task reversals
under conservative uncertainty without treating rounded ties as truth.
No model, task, or weights are selected to optimize a leaderboard;
the original cohort and formula are fixed as above.

## Early stopping on a fixed panel

The [historical τ²-Bench replay](studies/tau2-stopping/) checks when a
pairwise winner is already determined even if some repetitions remain
unobserved. It compares two reveal orders with the full answer and keeps
close races and ties distinct.

[Live early-stop evidence](RSIGAME-LIVE-STOP.md) separates actual graded
keeps from unchanged champions after ungraded checkpoints, with an
explicit policy for resetting or pausing the comparison streak.

## Exact strict-overtake sensitivity beyond one-query omissions

The one-query check alone cannot distinguish a leader that is robust to
two omissions from one robust to twelve. For this positive geometric-mean
score on a complete common query grid, a separate audit computes the
minimum number of omitted queries necessary for any challenger to strictly
outscore the original unique leader, retaining at least one query.

```sh
python3 clickbench_margin.py new-click.js | diff -u clickbench-margin-observed.json -
```

The new snapshot is pinned above; both old and new formulas are replayed
on those same data. Results:

| Selected cohort | Rule | Original leader | Minimum omissions for a strict overtake |
| --- | --- | --- | ---: |
| All categories (32) | Old | pgrust | 8 |
| All categories (32) | New | elosdb | 1 |
| Default-visible categories (19) | Old | CedarDB | 12 |
| Default-visible categories (19) | New | CedarDB | 7 |

The last two rows illustrate sensitivity changing even when the leading
name does not. These are not whole-site benchmarks. A strict overtake is
different from a tie or a change in score; the result does not rule out
ties at a smaller omission count. This is a worst-case sensitivity
diagnostic, not a recommendation to remove queries or a confidence
interval.

Why no exponential search is needed: for a fixed leader and challenger,
divide each challenger's positive query factor by the leader's.
A strict overtake means the product of the retained ratios is less
than one. For any fixed retained cardinality, the minimum possible
product uses the smallest ratios. Thus sorting once and accumulating
exact rational products gives the exact minimum omission count or
shows no strict overtake on any nonempty subset. Minimize over
challengers for the original leader. This fact applies to the
specified multiplicative order, not arbitrary leaderboard formulas.
The regression checks the calculation against exhaustive subset
enumeration for 7,380 positive rational vector pairs of lengths 1–4,
including ties and impossible reversals. Already-tied full leaders
are reported separately.

## Exact sensitivity to three-stage arithmetic weights

A separate experiment holds the published newer run rows and model
roster fixed. The three stage means are weighted by nonnegative weights
summing to one. At equal weights, the usual arithmetic ordering is
unchanged. For any pair of models, their score difference is affine in
two weights, so exact rational half-plane clipping gives the region in
which each stage-mean vector maximizes the weighted score.

```sh
python -B weight_regions.py NEW.csv --phase blind | diff -u playbench-weight-regions-observed.json -
python -B -m unittest test_weight_regions -v
```

On the same pinned newer PlayBench snapshot (Git blob
2ea2ce89508242465f4799db065a7da48eb03af5, above), the three
positive-area regions sum exactly to one:

| Model | Share of the three-weight simplex |
| --- | ---: |
| GPT-6.3 Astra | 46.10% |
| Qwen4 Max | 32.12% |
| MiniMax M4 | 21.78% |

![Three exact weighted-score regions; the equal-weight point is marked](docs/playbench-weight-regions.svg)

The figure is generated directly from the reported rational vertices,
with visible labels and percentages, not a sampled heatmap. Regenerate
using `python -B weight_regions_figure.py playbench-weight-regions-observed.json > docs/playbench-weight-regions.svg`.

The equal-weight winner is GPT-6.3 Astra, as in the original arithmetic
comparison. The other seven models never maximize this specific
weighted sum on the fixed snapshot. Fractions and exact vertices
(in stage order 1-1, 1-4, 2-1) appear in the JSON; identical mean
vectors share a region, and boundary-only ties are distinguished from
empty regions. A separate direct score/membership oracle agreed for
all 5,151 points on a subdivision-100 simplex lattice, including its
edges. Synthetic tests also exercise ties, point-only maxima, and
dominated vectors.

The area measure is an equal-geometric-area sensitivity diagnostic,
**not** a probability over real scoring choices, a recommendation to
change weights, a claim about current models, or a measure of statistical
uncertainty. Linear weighted scoring and convex clipping are established
methods; the contribution is an exact, reproducible audit of these
pinned rows, not a new mathematical algorithm. No benchmark runs were
performed and no source data was redistributed.

### Fixed predictions, ten different error priorities

The [handwritten digits replay](DIGITS-WEIGHT-REPLAY.md) holds 540 genuine
held-out samples and seven fitted classifiers' predictions fixed. On the
near-balanced test split, accuracy and both F1 averages agree on order;
when each class is separately weighted 10×, the winner switches for 8
and 9 and 8/210 pair-policy comparisons strictly reverse. Integer
score arithmetic agrees with sklearn's actual weighted accuracy.

### Paired correctness, not just aggregate accuracy

[Exact empirical paired rank sensitivity](DIGITS-PAIRED-ACCURACY.md)
replays two actual digits classifiers with matching saved prediction
fingerprints. Identical marginal accuracies admit different joint
tables and very different resampled rank reversals. Supply four paired
correctness counts; no model or third-party package is needed for the
integer calculation. The analysis is not a population significance test.

### Pooled and equal-fold F1 can rank identical predictions differently

[Fold aggregation audit](DIGITS-FOLD-F1.md) reports exact binary
pooled F1 and equal-fold mean, including pairwise order changes. With
actual fixed digits predictions, 30 stratified partition/class
conditions yielded one strict pair reversal out of 630 comparisons
and no changed winners. A six-row equal-support example also
demonstrates a genuine winner reversal. Run `python fold_f1.py folds.json`
with declared binary confusion counts per fold; no model API is used.

### Incomplete binary benchmark coverage

[Missing accuracy bounds](DIGITS-MISSING-ACCURACY.md) distinguish available-case,
shared-case and complete declared roster denominators. A native fixed
digits replay with deterministic position-only missingness shows both
available and shared observations favor the same model, but all three
full-roster rank relations remain possible. The exact bound is not a
confidence interval and does not impute missing results.

### Precision@k can change when the scores and labels do not

When the selection cutoff falls inside equal scores, an unspecified
tie order can hide a range of valid precision@k values. Run the exact,
standard-library-only audit on a complete declared roster:

```sh
python precision_ties.py rows.json --k 2
```

For example, `rows.json` may contain:

```json
[
  {"id":"a","score":2,"relevant":true},
  {"id":"b","score":1,"relevant":false},
  {"id":"c","score":1,"relevant":true}
]
```

The score is a declared integer priority (higher is better), and labels
are Boolean. This example returns precision bounds 1/2 to 1. Any
exactly tied integer scores share their block, not an arbitrary sort order.
For noninteger scores, keep the original ordering and equality when
converting to integer priorities; do not round a continuous score
merely to use this checker.

Let H be relevant rows strictly above the boundary, T the boundary
block size, P its relevant count, and S the remaining top-k slots.
The exact count bounds are H + max(0, S - (T-P)) and H + min(S,P).
Each is attained by an ordering of the tied rows; divide by k.
An exhaustive independent subset oracle checked 5,910 small
roster/cutoff configurations. These are finite-roster bounds, not a
confidence interval or estimated metric for a population.

#### Actual fixed digits model scores

```sh
python digits_precision_ties.py | diff -u digits-precision-ties-observed.json -
```

The optional replay uses actual sklearn 1.8.0 / NumPy 2.3.5 on the
same stratified 540-image held-out split (random state 42), with
uniform KNN vote scores. In an initial comparison of 3- and 11-neighbor
models, no strict reversal appeared at the tested cutoffs. The wider,
exploratory panel checks 1, 3, 5, 11, 21 neighbors, all ten digits,
and k = 10, 25, 50, 100. Every vote ratio was verified to match the
native probability, and the replay records test-index and vote hashes.

Of 200 model/digit/cutoff conditions, **48** have nontrivial bounds.
Among 400 pair comparisons, **7** have guaranteed strict order from
nonoverlapping bounds. Nine strictly reverse under two demonstrated
**shared** roster orders: relevant-first vs irrelevant-first before
a stable descending-score sort. Those are label-dependent stress
orders, not recommended evaluation orders.

For digit 1, k=25, the 1-neighbor model has 22–25 relevant results,
while 21-neighbor has 24 in either order. The two stress orders
therefore give 22 vs 24 and 25 vs 24, without changing any model
score or label. All 200 calculated extrema agree with actual stable
NumPy sort controls. The [frozen observation](digits-precision-ties-observed.json)
lists all nine reversals, not just the example.

Overlapping independent bounds alone do not imply a feasible paired
reversal under a single shared row order; the nine reversals here
were actually observed. No model API is used. This is an exploratory
tie-policy sensitivity replay, not a claim that KNN is the best
retrieval model or a recommendation to select a favorable tie order.

### Ranked average precision can change with tie order too

[Exact rank-AP bounds](average_precision_ties.py) use *rank-based* average
precision: sum of precision at each relevant rank divided by the total
number of relevant items. This is a different definition from a
threshold-group metric such as scikit-learn's `average_precision_score`.
Provide a complete roster of unique IDs, exact integer scores and
Boolean relevance, with at least one positive:

```sh
python average_precision_ties.py rows.json
python digits_average_precision_ties.py | diff -u digits-average-precision-ties-observed.json -
python -m unittest -v test_average_precision_ties
```

For a score block with size `m`, `p` relevant items, `b` preceding
items and `h` preceding relevant items, the maximum block contribution
before normalization is the sum of `(h+j)/(b+j)` for j from 1 to p;
the minimum uses `(h+j)/(b+m-p+j)`. The extremes are attained by putting
all relevant items first or last within every tied block. Moving one
relevant item ahead of an adjacent nonrelevant item increases its
own precision and leaves the contributions at later ranks unchanged.
The implementation sums exact fractions, not rounded endpoints.
An exhaustive permutation oracle checked 1,302 small rosters.

Using the same native sklearn 1.8.0 digits split and five KNN vote vectors
as the precision@k experiment, with 540 held-out rows and ten one-vs-rest
targets, actual stable relevance-first/last sorts matched every exact
bound:

| Result | Count |
| --- | ---: |
| Rank-AP conditions whose ties change AP | 32 / 50 |
| Pair comparisons with guaranteed strict order across all ties | 16 / 100 |
| Strict order reversals under two shared synthetic tie policies | 28 / 100 |

The widest rank-AP range (digit 1, one neighbor) was
0.8465679313 to 1.0, with unchanged votes and labels. The native sklearn
threshold AP was 0.9482758621. Two fresh executions produced identical
[frozen observations](digits-average-precision-ties-observed.json).
These are deterministic sensitivity results, not independent
statistical trial counts or a proposed favorable ranking policy.

The threshold-group metric was inside the rank-AP interval for those
50 conditions, but that is **not a general bound on threshold AP**.
A native sklearn control with scores [2,1,1] and labels [0,1,1] has
fixed rank AP 7/12 despite the tie; threshold AP is 2/3. Both apply
their own definition. Do not represent them as interchangeable,
infer unobserved score differences, or claim one is erroneous.

- [Same-row-count evaluation roster replay](DIGITS-ROSTER-REPLAY.md): two omitted-and-repeated IDs reverse real fixed Digits scores; exact ID membership audit detects both.

### Resampling the evaluation unit can alter paired rank sensitivity

On the same held-out public Digits sample and unchanged fixed predictions,
compare two explicit empirical schemes: draw 540 individual paired
rows, or draw ten whole digit-label groups with replacement and retain all
rows of each chosen group. This deliberately changes the unit of
resampling, not the classifiers or original roster.

| Stipulated unit | KNN ahead | Tie | Logistic ahead |
| --- | ---: | ---: | ---: |
| Individual rows | 79.983772% | 8.302837% | 11.713391% |
| Whole digit-label groups | 75.227774% | 9.115389% | 15.656837% |

The original observed scores are still 533/540 and 530/540. All prediction
and roster fingerprints match the earlier paired benchmark. The group
sizes are unequal (52–55), and the resampled total row count may change.
For each draw the two classifiers share that total, so the sign of
their micro-accuracy difference is exactly the sign of the sum of paired
correct-count deltas for drawn groups. Integer convolution counts all
10^10 ordered group choices, including 1,565,683,704 reversals.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python digits_group_resample.py
python -m unittest test_group_resample -v
```

Use `python group_resample.py groups.json` on an independently declared
partition of paired outcomes. Supply an array of named groups with
`id`, `rows`, `a_only`, and `b_only`, counted on the same rows for
both models. The CLI checks identifiers, bounds, integer counts and
duplicate JSON members. It does not infer group labels, verify actual
case identity or cluster independence, or compute macro-accuracy.
Digit label is only a deliberately chosen grouping for this illustration,
not a justified independent sampling cluster. The empirical percentages
are not a confidence interval, p-value, inferential probability, or
recommendation to select a resampling scheme after seeing results.
The exhaustive test compares direct micro-accuracy differences for
780 small unequal-size group configurations (163,480 ordered draws). [Frozen observation](digits-group-resample-observed.json).

### Identical rank and threshold decisions do not establish equal probability quality

[The paired binary probability receipt](probability_brier_receipt.py)
compares two declared forecasts for each fixed outcome using exact
rational Brier score (mean squared probability error; lower is better).
It separately reports whether the full weak order, including all ties,
and decisions at the inclusive 1/2 threshold match. Supply a nonempty
JSON array of `{"id":"row-1","truth":true,"a":"0.9","b":"3/4"}`
records with unique IDs, boolean outcomes and exact nonnegative decimal
or fraction strings in [0,1]. It rejects duplicate JSON members, invalid
probabilities and an excessive denominator budget. The output does not
reveal IDs or predictions. It measures the supplied paired sample, not
population calibration, expected utility, reliability diagrams or
whether a model's probabilities are trustworthy outside this sample.

```sh
python probability_brier_receipt.py paired-forecasts.json
python -B digits_probability_replay.py
python -B -m unittest test_probability_brier_receipt -v
```

The native replay uses the existing public scikit-learn Digits data,
fixed seed 42 and stratified 70/30 split (540 held-out predictions),
k-nearest-neighbor votes with k=11. For each digit, treat that label versus
all others as a binary forecast. A is the original vote fraction p; B is
the deliberately less extreme `1/4 + p/2`. This transform is strictly
increasing, preserves ties and keeps the 1/2 decision threshold fixed;
these are ten separate binary comparisons, not a renormalized multiclass
probability vector.

Observed with scikit-learn 1.8.0: all ten weak orders and threshold
decisions were identical, and actual scikit-learn ROC AUC and average
precision agreed in every pair. Yet all ten Brier scores worsened, as
verified by the independent exact rational calculation. For example:

| Digit | Original Brier | Transformed Brier |
| --- | ---: | ---: |
| 0 | 0.00066 | 0.06313 |
| 5 | 0.00344 | 0.06525 |
| 8 | 0.01129 | 0.07189 |

[Observed results for all ten digits](digits-probability-observed.json).
The 540-row fixed vote array SHA-256 is
`c5c854949877aa46dd21bfaaa6c000b48cb0d9bd1894a6437db283347929b878`.
The transform was deliberately chosen as a control, not calibrated or
selected using the holdout. No new model service or paid API was used.
The result demonstrates why a leaderboard based only on ranking or
thresholded decisions cannot establish equal probabilistic error; it is
not a recommendation that sharper probabilities are always better.

### A calibration leaderboard can reverse when only the bin count changes

The paired probability receipt optionally reports empirical equal-width
expected calibration error (ECE) for explicitly chosen bin counts:

```sh
python probability_brier_receipt.py paired-forecasts.json --ece-bins 1 2 4 8 16 32
python -B digits_calibration_bins.py
```

For each bin, it sums the exact probability-minus-outcome residuals,
takes the absolute value of that sum, and divides the aggregate by the
fixed sample size. Bins are left-inclusive, right-exclusive except the
last includes 1; empty bins contribute zero. The one-bin case measures
absolute aggregate bias and is not a recommendation for calibration
ranking. The receipt reports exact fractions, occupied bins, and
whether strict lower-error winners differ across these bin counts.
No raw predictions or IDs are printed. It accepts up to 16 distinct
counts from 1 to 128, using the existing paired-forecast validation.
Nested refinements can only increase or maintain empirical ECE for the
same forecasts, by the triangle inequality, but may change comparisons.

The native replay trained k-nearest-neighbor models with k=3 and k=11
on the same fixed scikit-learn Digits holdout as above (540 rows,
stratified split seed 42). The models, outcomes and six bin counts
remain fixed; ten one-vs-rest binary forecasts are compared. An
independent NumPy weighted-bin-mean calculation agrees with the exact
rational receipt in all 120 model/class/bin combinations. Observed
scikit-learn 1.8.0, NumPy 2.3.5:

| Digit | Bins | k=3 ECE | k=11 ECE | Lower error |
| --- | ---: | ---: | ---: | --- |
| 0 | 1 | 0.000617 | 0.000168 | k=11 |
| 0 | 2 | 0.000617 | 0.001852 | k=3 |
| 5 | 4 | 0.003086 | 0.002189 | k=11 |
| 5 | 8 | 0.003086 | 0.004882 | k=3 |
| 8 | 1 | 0.008025 | 0.007744 | k=11 |
| 8 | 2 | 0.008025 | 0.009764 | k=3 |

Strict ECE winner changes occur for 4 of the 10 digits (0, 4, 5, 8).
For digit 5 even four versus eight bins reverses the order while Brier
scores remain fixed (0.002263 versus 0.003444). This is a descriptive
sensitivity study, not population calibration evidence, a model
selection recommendation, or proof that more bins are always better.
Do not choose the bin policy after observing leaderboard winners.
[All ten results, exact fractions and vote hashes](digits-calibration-bins-observed.json)
are reproducible from the fixed public dataset. Tests include exhaustive
small nested refinement controls, exact boundary cases and native replay.

### Same ranked predictions, different precision–recall integration

A label such as “PR AUC” can conceal a choice of formula. The exact
threshold-group average precision (right-step integration of precision
over recall changes) differs from linear trapezoidal area between the
same precision–recall points. Neither changes the ranking or the data.

```sh
python pr_integration_receipt.py rows.json
python digits_pr_integration.py
python -m unittest test_pr_integration_receipt -v
```

Provide one JSON array of distinct string IDs and Boolean truth labels,
with `a` and `b` integer scores for two fixed prediction vectors:
`{"id":"case","truth":true,"a":1,"b":2}`. Both truth classes are
required. Scores sharing the same value enter the same threshold block.
The verifier starts at recall 0, precision 1 and compares exact rational
summaries; it reports both pair orders (including ties) and any strict
reversal without exposing IDs. Scope 2–2048 rows, up to 512 thresholds
per score vector, 1 MiB input. Exit 0 means a valid analysis (including a
reversal), 2 means unavailable. No arbitrary continuous score rounding,
model training or validity claim about the intended choice of metric.

Native scikit-learn 1.8.0 and NumPy 2.3.5, fixed 540-case stratified
Digits split, 5 KNN vote vectors (k=1,3,5,11,21). All 50 digit×model
metric pairs agreed with the independently grouped exact formulas
within 1e-12. Among 100 within-digit model comparisons, **five strict
orders reversed** solely by choosing the integration formula.
For digit 1, k=1 vs k=11:

| Formula | k=1 | k=11 | Better |
| --- | ---: | ---: | --- |
| Threshold AP | 0.948276 | 0.953720 | 11 |
| Trapezoidal PR area | 0.974138 | 0.970489 | 1 |

The top set for digit 5 changed from a four-way AP tie (k=1,3,5,11)
to k=1 alone under trapezoidal area. No unique AP champion was replaced;
do not claim a general winner reversal or new model advantage.
The [recorded observations](digits-pr-integration-observed.json)
include exact rational scores, roster and vote hashes. Two runs
produced byte-identical JSON; 1,134 small cases also agreed with
an independent explicit-threshold oracle. This is a finite
formula-sensitivity study, not a proposal to choose the more favorable
metric after seeing results. Declare integration rules before evaluation.

## Exact feature overlap can change which model wins

On the actual UCI Wine Quality red CSV (1,599 rows, 11 numeric inputs),
there are 1,359 distinct exact numeric feature keys. This is an
observation about identical feature vectors, not proof that the rows
represent the same physical sample or that a benchmark is invalid.

We preselect seeds 17, 29, 42, 71 and 101, create five stratified
400-row test sets, and compare standardized 1-neighbor and 5-neighbor
classifiers using scikit-learn 1.8.0 / NumPy 2.3.5. For each split,
the test rows are unchanged across three training conditions:

- Full training set.
- Remove only training rows with exact feature keys shared by the test set.
- Remove the same number of training rows via seeded random sampling
  (a training-size control, not necessarily an overlap-free control).

Feature keys are numeric decimal tuples of the eleven input columns;
quality labels are deliberately excluded from the overlap test.
All conditions preserve the original training-row order. Each scaler is
fit only on that condition's training data. Original
overlap affects 88–94 of the 400 held-out rows. Removing matching
training rows eliminates all exact feature overlap; the matched-size
random subsets retain 81–91 overlapping test rows.

| Training condition | 1-NN exact-label wins over 5-NN | 5-NN wins over 1-NN |
| --- | ---: | ---: |
| Full | 5/5 | 0/5 |
| Remove same number randomly | 5/5 | 0/5 |
| Remove overlapping feature keys | 1/5 | 4/5 |

For seed 42, the full set scores 253/400 vs 241/400 correct;
the matched-size random control scores 246/400 vs 240/400;
the overlap-removed set scores 205/400 vs 223/400.
The [raw observed results](observed-wine-feature-overlap.json)
include exact counts and summed absolute label errors for every split;
two independent runs returned byte-identical JSON.

```sh
python -m pip install scikit-learn==1.8.0 numpy==2.3.5
# Download and extract UCI Wine Quality's winequality-red.csv.
python -B wine_feature_overlap_replay.py winequality-red.csv
python -B -m unittest test_feature_overlap -v
```

The replay requires the exact CSV SHA-256
`4a402cf041b025d4566d954c3b9ba8635a3a8a01e039005d97d6a710278cf05e`.
Dataset files are not bundled. Source: Cortez, Cerdeira, Almeida, Matos
and Reis (2009), [Wine Quality, UCI Machine Learning Repository](https://archive.ics.uci.edu/dataset/186/wine%2Bquality),
[DOI 10.24432/C56S3T](https://doi.org/10.24432/C56S3T), CC BY 4.0.

The dependency-free `feature_overlap.audit` function reports exact
shared keys and row counts/positions from independently prepared,
hashable split keys. It does not guess feature identity, detect
near-duplicates, infer real-world sample provenance, or decide whether
overlap is permissible. Different training subsets also change their
feature distribution; the equal-size random arm controls only size,
not all distribution effects. The five test sets overlap, so these
are paired descriptive controls, not independent trials, universal
leakage prevalence, or a significance test.

### Check your own train/test CSVs

No ML package needed. Explicitly select the columns that define matching input
features (exclude targets, split markers, and unrelated row identifiers):

```sh
python split_overlap_csv.py train.csv test.csv --column customer_id --column amount --decimal-column amount
```

By default fields match as literal strings, so identifiers `001` and `1`
remain different. Opt individual numeric columns into exact decimal equality
(`1.00` equals `1e0` without rounding to binary floats). Header order can
differ. UTF-8 with optional BOM and quoted multiline fields are supported;
select `--delimiter ';'` for semicolon-separated files. Empty selected
values, ambiguous headers, malformed records, non-finite decimal values,
and empty splits are rejected rather than silently dropped.

The JSON reports shared distinct keys, matching row counts, and zero-based
data-record indices (not physical line numbers), never the feature values.
Exit status 0 means disjoint under the chosen key, 1 means exact overlap,
and 2 means unavailable or invalid input. This in-memory utility does not
detect semantic/near duplicates, validate provenance, compare targets, or
decide whether overlap is justified. Review chosen columns before interpreting
the result.

### The estimator can use training rows only while preprocessing leaks held-out features

Scikit-learn's [data leakage guidance](https://scikit-learn.org/stable/common_pitfalls.html) requires learned preprocessing to fit training data only. This is a separate boundary from overlapping training/test records and test-selected thresholds. A bounded read-only fit-roster receipt checks independently approved train/test row IDs against a captured roster for every named fitted stage:

```sh
python -S -B fit_roster_receipt.py approved.json observed.json
```

The approved object has `train_ids`, `test_ids`, and `stages` arrays of unique literal strings. The observed object has a `stages` array of objects containing `stage` and `fit_ids`. One exact train-membership fit is required per declared stage under this closed full-fit contract. No order, multiplicity, unseen calls, partial-fit, cross-validation or authenticity of a supplied trace is inferred; missing or extra named stages and held-out membership do not match. Exit 0 means all provided declared rosters match, 1 mismatch, 2 unavailable. Output contains counts rather than row IDs.

The actual [native replay](preprocessing_fit_replay.py) instruments fitted scaler and kNN calls using retained pandas row indices. Five fixed splits each on sklearn's bundled Digits and Wine; the approved train/test and estimator model fits remain identical in membership. Only StandardScaler's fit roster changes from training rows to all feature rows (no held-out labels used). With scikit-learn 1.8.0, numpy 2.3.5 and pandas 2.2.3, held-out accuracy changes in both directions: Digits seed 11, k=1/k=9 counts **525/526 → 527/524** (540 held-out rows), a strict winner reversal; Wine seed 55 changes from 51/52 to 51/51 (54 rows). The other eight split winners remain unchanged. All ten global-fit stage rosters correctly fail the independent membership receipt even when scores or winners do not change. This is a bounded demonstration of known leakage, not a new algorithm, performance improvement, or estimate of general inflation.

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python -B preprocessing_fit_replay.py --export fit-evidence
python -S -B fit_roster_receipt.py fit-evidence/approved.json fit-evidence/train_only.json
python -S -B fit_roster_receipt.py fit-evidence/approved.json fit-evidence/global_feature_fit.json
```

The last command intentionally exits 1. [All ten recorded observations](preprocessing-fit-observed.json) include exact prediction digests, stage counts and both model winners. The exported row IDs refer only to the public bundled Digits fixture. A declared roster is evidence to check, not proof of undisclosed operations.

**Equal fit counts and even identical predictions do not establish a clean cross-validation fold.** The same receipt now supports an explicit fold inventory:

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python -B crossval_fit_replay.py --export cv-evidence
python -S -B fit_roster_receipt.py --folds cv-evidence/approved.json cv-evidence/actual_pipeline.json
python -S -B fit_roster_receipt.py --folds cv-evidence/approved.json cv-evidence/equal_count_contamination.json
```

The approved and observed JSON each contain a `folds` list. Add a unique `fold` string to each single-fold object described above; each fold is separately checked against its own train/test split and fitted stages. Missing, unexpected or swapped fold labels fail even when row IDs appear in other folds' legitimate train split.

Actual sklearn 1.8.0 `cross_validate(Pipeline(...), return_estimator=True, return_indices=True)` on bundled Digits (five fixed stratified folds, seed 11, StandardScaler and kNN3) produces five cloned fit traces. Independently precomputed split indices match returned indices. The deliberate alternative replaces ten approved training feature rows with ten held-out feature rows **only in scaler fitting**, preserving the exact sample count seen by the fitted scaler; the classifier still uses the original training roster. All five folds have identical per-row predictions, scores and sample counts in this control (1,797 held-out predictions total), yet every contaminated scaler roster is rejected. Correct pipeline traces match, and cyclically reassigned fold identities are also rejected. [Frozen native observations](crossval-fit-observed.json) retain prediction digests, exact counts and per-fold receipt verdicts. This does not assume unseen leakage is discoverable, nor imply that every leakage changes accuracy.

### Selecting a threshold on test labels changes the comparison

For declared disjoint calibration and held-out binary score files,
select the highest F1 threshold on calibration labels only, then
evaluate that frozen threshold on test labels:

```sh
python threshold_selection_receipt.py calibration.json test.json
```

Each file is a JSON array of unique literal IDs, boolean truths and
exact decimal/fraction score strings in [0,1], for example
`{"id":"c01","truth":true,"score":"2/3"}`. Both classes are required,
and overlapping IDs are refused. The checker groups tied scores,
uses score >= threshold, and chooses the greatest threshold on an exact
F1 tie. An explicitly requested `--diagnostic-test-optimization`
reports the test-selected threshold separately; it is an optimistic
diagnostic, not a held-out evaluation or a choice to deploy.

The fixed native Digits replay uses positive digit 8, two KNN models
(k=3 and k=9), stratified 60/20/20 train/calibration/test splits for
five prespecified seeds and exact vote fractions. Independent sklearn
F1 matched each reported test value. With the same predictions and
test rows, held-out and test-optimized winners were:

| Seed | Calibration-selected threshold on test | Test-selected threshold on test |
| --- | --- | --- |
| 11 | tie | tie |
| 22 | k=3 | k=3 |
| 33 | k=3 | k=3 |
| 44 | k=9 | k=3 |
| 55 | k=3 | k=3 |

For seed 44, held-out F1 is 33/34 vs 34/35; using test labels to tune
the thresholds changes the k=3 score to 70/71 while k=9 remains
34/35. The strict winner reverses without a new model or prediction.
Two actual runs of pinned sklearn 1.8.0 / NumPy 2.3.5 generated
identical [observations](digits-threshold-selection-observed.json).

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python digits_threshold_selection_replay.py
python -m unittest -v test_threshold_selection_receipt
```

These are five finite experimental splits, not an estimate of model
superiority or generalization uncertainty. Disjoint row IDs alone do
not establish that features, groups, model fitting and calibration
were independent. The receipt cannot detect all leakage; record the
selection history separately.

### Abstention can improve reported accuracy by answering fewer questions

A confidence cutoff is not an equal-coverage comparison. The
[coverage receipt](coverage_receipt.py) keeps all-row accuracy, accepted
counts, conditional accuracy, and correct answers per **all** rows
separate. It uses exact confidence fractions and never splits a tied
confidence group using labels, row order, or arbitrary tie-breaking.

```sh
python -S -B coverage_receipt.py paired.json --threshold 9/10 --min-coverage 9/10
```

Supply 1–10,000 unique paired literal IDs, two exact confidence strings
and two boolean correctness values, for example
`{"id":"case1","a_confidence":"2/3","a_correct":true,"b_confidence":"1","b_correct":false}`.
The threshold includes scores at the boundary. The minimum-coverage
policy chooses the highest observed confidence threshold reaching the
declared minimum, without optimizing labels. It reports achieved
coverage rather than pretending that discrete confidence groups yield
the target exactly. Joint positive accepted counts are counts reachable
by both models via whole score groups; they do not imply identical
accepted IDs. Equal coverage is reported explicitly and a zero-answer
policy has no conditional accuracy. Exit 0 is successful evaluation,
not a claim that one model passes a performance target.

In a pinned native multiclass Digits replay (scikit-learn 1.8.0,
NumPy 2.3.5), two KNN models k=3 and k=9 use the same 540 held-out cases
for each of five prespecified stratified splits. All-row accuracy
favored k=3 in every split. At the **same** 0.9 confidence cutoff, k=9
had higher conditional accuracy in every split but consistently
answered fewer cases. For seed 11:

| Policy | k=3 correct / answered | k=9 correct / answered |
|---|---:|---:|
| All 540 | 533/540 | 531/540 |
| Confidence ≥0.9 | 516/519 | 445/445 |
| At least 90% coverage (whole groups) | 516/519 | 490/490 |

Across the five splits, 540 was the only common positive accepted count
attainable by both models without splitting confidence groups. Thus
higher conditional accuracy at the selected policy is not by itself
evidence of higher accuracy at identical coverage. The native replay
independently checks each accuracy with sklearn, and stores exact
[observations](digits-coverage-observed.json).

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python digits_coverage_replay.py
python -m unittest test_coverage_receipt -v
```

This measures supplied correctness and confidence, not calibration,
identity provenance, valid confidence scores, generalization or a
recommendation to deploy an abstention policy. No external model calls.

### Exact feature disjointness does not establish source-lineage disjointness

A transformed sample can be numerically different from its source and
still disclose the held-out example to training. This controlled
[Digits replay](digits_lineage_leakage_replay.py) uses the native bundled
1,797-row scikit-learn dataset, with five preselected stratified 70/30
splits (seeds 11, 22, 33, 44, 55), 1- and 9-nearest-neighbor classifiers
and one authored transformation: multiply pixels by 0.99. It is a
deliberate sensitivity experiment, not an allegation that the original
Digits dataset is contaminated.

For each fixed 540-original test panel, both training variants share the
same 1,257 original training rows and add 540 scaled variants. The
disjoint-source control samples distinct training-side source rows within
each class to match the added test-side class counts; the shared-source
variant deliberately uses the held-out originals as the source of the
added variants. Both variants therefore have 1,797 training rows with
identical class histograms and the same test IDs.

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python -B digits_lineage_leakage_replay.py
```

Actual scikit-learn 1.8.0 / NumPy 2.3.5, [recorded result](digits-lineage-leakage-observed.json):

| Seed | 1-NN clean | 1-NN shared | 9-NN clean | 9-NN shared |
| ---: | ---: | ---: | ---: | ---: |
| 11 | 533/540 | 540/540 | 532/540 | 538/540 |
| 22 | 534/540 | 540/540 | 533/540 | 537/540 |
| 33 | 535/540 | 540/540 | 533/540 | 536/540 |
| 44 | 532/540 | 540/540 | 530/540 | 532/540 |
| 55 | 531/540 | 540/540 | 530/540 | 534/540 |

The exact feature-key audit found **zero shared keys in every variant**
across all five splits; explicit source-ID overlap was 0 in the clean
variant and 540 in every deliberately contaminated variant. 1-NN gained
5–9 correct predictions and appeared perfect in all five contaminated
panels; there was no rank reversal between these two classifiers.
This small, artificial perturbation is intentionally favorable to local
nearest-neighbor matching, and does not estimate real-world leakage rates
or general model performance.

**Check your own pre-processing lineage.** Keep a stable source ID from
before augmentation and split its descendants as a group. For the exact
seed-11 fixture, export the generated row IDs, source IDs and little-endian
float64 feature SHA-256 values (no images) to a new directory:

```sh
python -B digits_lineage_leakage_replay.py --export-lineage lineage-demo
python -S -B split_overlap_csv.py lineage-demo/shared_sources.csv lineage-demo/test.csv --column feature_sha256
python -S -B split_overlap_csv.py lineage-demo/shared_sources.csv lineage-demo/test.csv --column source_id
python -S -B split_overlap_csv.py lineage-demo/disjoint_sources.csv lineage-demo/test.csv --column source_id
```

Expect exits 0, 1, 0 respectively for the three checks. The native test
actually invokes the existing CLI under both policies. Source IDs are
known authored lineage here, not writer identifiers. An absent or wrong
source ID cannot be recovered by this exact-key receipt. Neither disjoint
IDs nor disjoint exact feature hashes rule out every form of leakage.

## A label-filtered confusion matrix is not the accuracy of a truth-selected cohort

[scikit-learn confusion_matrix](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.confusion_matrix.html)
supports selecting a subset of labels. Its two-axis selected matrix excludes
a row with an out-of-scope prediction even if its truth is in scope. If
an analyst divides its trace by the sum and reads that as accuracy on
the entire truth-selected subset, the denominator can differ by model.

```sh
python -S -B label_scope_receipt.py paired.json --label yes --label no --require-equal-population
```

The input is up to 10,000 unique paired JSON rows
`{"id":"sample-1","truth":"yes","a":"yes","b":"other"}` with literal
strings, and explicit selected labels. The receipt separates all-row
accuracy, accuracy on the fixed truth-selected cohort (including
out-of-label prediction errors), and the trace/sum of the two-axis matrix.
It returns exact fractional scores, actual denominators, excluded counts,
and ranking differences, without exposing row IDs or prediction values.
Zero matrix rows yield an unavailable conditional score, not zero error.
Exit 0 means the diagnostic ran, or 1 under the explicit population gate
if either matrix omits a truth-selected row; 2 means review unavailable.
This is not a claim which cohort an evaluator should select, nor a
scikit-learn defect or a measure of statistical uncertainty.

[Actual Digits experiment](digits-label-scope-observed.json):
on the same stratified 540-case test split (seed 42), five fixed KNN
models (1,3,5,7,9) are compared for every leave-one-label-out scope and
every unordered pair (100 comparisons). The native confusion matrix and
native truth-subset accuracy agree with the corresponding two receipt
quantities. Eight truth-cohort ties become apparent winners under matrix
trace/sum; no strict reversal occurs in this actual model grid. For
example, after omitting digit 1, KNN1 and KNN5 each get 478/485 correct,
but different omitted erroneous predictions yield 478/482 and 478/483.
The selected-label populations differ; those apparent winners are not
evidence of superior accuracy on the same cohort.

A separate invented ten-row control gives A 8/10 correct and B 5/10;
B's five out-of-label predictions are omitted from the matrix so its
conditional 5/5 appears higher than A's 8/10. That is a deliberate
strict reversal example, not a real model performance claim.

```sh
python -B digits_label_scope_replay.py
```

Native replay dependencies: scikit-learn 1.8.0, NumPy 2.3.5. Training is
local on the built-in Digits dataset; no API calls or new benchmark
leaderboard claims.

## Score export precision can change AUC without changing model predictions

A fixed held-out prediction matrix from two actual classifiers trained on
scikit-learn's bundled [Digits dataset](https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html)
was projected to NumPy float32, float16, and three decimal places.
The reference float64 scores and the class identities were retained.
For each one-vs-rest class, an exact independent positive-versus-negative
pair count measures loss/tie/win transitions; the rational AUC is verified
against native `roc_auc_score` in all 60 comparisons.

[Local observations](digits-score-precision-observed.json), sklearn 1.8.0,
NumPy 2.3.5, stratified 540-row split (seed 42):

| Model | Representation | Classes with exact AUC changes | Newly tied cross-label pairs |
| --- | --- | ---: | ---: |
| Gaussian NB | float32 | 10/10 | 4,948 |
| Gaussian NB | float16 | 10/10 | 21,120 |
| Gaussian NB | round to 3 decimal places | 10/10 | 31,582 |
| Logistic regression | float32 / float16 | 0/10 each | 0 each |
| Logistic regression | round to 3 decimal places | 2/10 | 4 |

The pair counts aggregate across ten separate one-vs-rest comparisons,
not unique records. No strict reversals or broken ties occurred under
these particular monotonic projections, but AUC can increase or decrease
as distinct scores coalesce. A deliberately constructed pair control
shows that two opposite transitions can cancel in AUC even when the
individual comparisons change. Floating point metric rounding alone
is not counted as a change: compare exact rational counts.

```sh
python -B score_order_receipt.py original.csv delivered.csv
python -B -m unittest test_score_order_receipt -v
python -B digits_score_precision.py
```

Both CSV exports require exact headers `id,label,score`, unique IDs, the
same truth labels (0/1) and decimal probabilities from 0 to 1. Row order
may differ. Exit 0 means the tested cross-label order—including ties—is
unchanged; 1 means a changed comparison even if aggregate AUC matches;
2 means unavailable evidence. Bound: 5,000 rows, 2 million cross-label
pairs, 8 MiB per UTF-8 CSV. No instance IDs or score values are echoed.
This is not magnitude fidelity, calibration, same-class ordering,
unweighted multilabel equivalence, ranking causality or model improvement.
The native test checks the actual metric against exact counts and
requires a measured effect, not cross-platform bit-identical training.


## Macro-F1 can change winners when each model receives a different class roster

[Explicit macro-F1 roster receipt](DIGITS-MACRO-ROSTER.md) uses the
same truth-selected cohort and same paired predictions, but compares
a fixed class list with the per-model union of true/predicted labels.
Actual fixed Digits predictions yield 42 strict reversals across 945
model-pair comparisons, with one changed winner. All 630 scores match
native scikit-learn. The four-row counterexample and offline CLI make
the denominator choice directly inspectable.


The [paired omission sensitivity](DIGITS-MACRO-ROSTER.md#does-the-observed-winner-reversal-survive-a-small-change-in-the-test-cohort)
counts all 106 one-row and 5,565 two-row removals from the specific
4/8 cohort: the original strict winner reversal remains in 103 and
5,254 respectively. It preserves the same omissions across models and
policies and is descriptive, not a statistical significance test.

### A fixed accepted quota can flip a rank when confidence ties are split

A user may demand exactly 90% coverage rather than an attainable whole
confidence group. [Quota tie receipt](quota_tie_receipt.py) evaluates the
exact conditional correctness bounds for each model independently. If an
explicit full shared priority permutation is supplied, it also evaluates
the actually selected rows without revealing their IDs.

```sh
python -S -B quota_tie_receipt.py paired.json --quota 486 --tie-order priority.json
```

The input rows use the same paired schema as [coverage_receipt.py](coverage_receipt.py);
priority.json is a JSON array containing each paired ID exactly once in
most-preferred-first order. Without priority, the receipt retains the minimum
and maximum correct count per model under independent boundary choices. The
difference interval is conservative for a common priority: it does **not**
assert two opposing extremes can be attained jointly. A confidence group
must not be split using correctness labels; the extrema are diagnostic
math, not a selection policy.

A real pinned Digits replay (scikit-learn 1.8.0/NumPy 2.3.5) keeps the earlier
five 540-row held-out rosters and KNN k=3/k=9 votes fixed, then applies the same
34 label-blind priority permutations to both models (ascending/descending IDs
and pseudorandom seeds 0–31), using descending confidence, stable tie ordering.
At exactly 486 accepted rows in split seed 33, the observed A-minus-B correct
count spans -1 to +1 while all predictions, truth, scores and coverage remain
unchanged; independent extrema span -2 to +1. Across every quota 1–540,
strict opposing winners occur in 17, 176, 36, 389 and 136 quotas across those
five seeds. This is an exploratory finite sensitivity scan, not a probability
that a model will win or a suggestion to optimize priority after seeing labels.
All 170 actual 90%-quota comparisons agree with independent native accuracy
and cumulative ordering.

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python -B digits_quota_tie_replay.py
python -B -m unittest test_quota_tie_receipt
```

[Recorded native results](digits-quota-tie-observed.json) include priority
digests, extreme observed examples and independent bounds. Exhaustive small
roster tests show that independent extrema can overstate attainable shared
rank changes. No inference, calibration, label validity, or confidence
interval is asserted.

#### Exact attainable extrema under one common priority

```sh
python -S -B quota_tie_receipt.py paired.json --quota 486 --shared-exact
```

The opt-in solver gives **sharp** lower and upper A-minus-B correct-count
extrema over all common priority permutations, for at most 128 overlapping
boundary-tie cases (larger overlap returns unavailable, not a guess).
Independent extrema remain a separate field. With identical two-row ties
and identical correctness, independent extrema are [-1,+1], but any common
priority selects the same row and the exact attainable gap is [0,0].

**Why the dynamic program is exact.** Let the two boundary tie sets be
\(A\) and \(B\), with shared set \(C=A\cap B\). Under any common total
priority, the selected subsets of \(C\) are prefixes of the same
intersection order, hence are nested. Consider each orientation (A's
prefix shorter or B's prefix shorter). Every intersection item is either
selected by both, selected only by the longer prefix, or by neither.
A dynamic program tracks the counts assigned to the first two groups
and the min/max integer correctness-gap contribution for each state.
The remaining quotas are filled from the disjoint outside-boundary sets;
their correct-count extrema are directly determined by their correct and
incorrect inventories. Cases strictly above the boundary contribute a
fixed gap. Conversely, every feasible assignment can be realized by
ordering the selected outside items first, then the intersection groups
(both, longer only, neither), then the unselected outside items. Thus
each extremum has a common total priority witness. No such witness IDs
are exposed or recommended as a policy.

For the same five actual held-out 90% quota rosters:

| Split seed | Gap observed in 34 label-blind priorities | Exact common-priority gap |
| --- | --- | --- |
| 11 | -3 to -2 | -3 to 0 |
| 22 | -3 to 0 | -3 to +2 |
| 33 | -1 to +1 | -2 to +1 |
| 44 | -1 to 0 | -1 to +2 |
| 55 | -2 to 0 | -2 to +2 |

The bounded finite solver establishes that strict opposing winners are
attainable in four of the five rosters, versus one observed among the
34 trial priorities at this quota. Here independent extrema coincide
with exact common extrema, but need not do so generally. The exactness
is verified by brute-force enumeration of all common priorities for
25 four-row and 20 six-row small fixture rosters under multiple quotas.
This is an exposure of the tie-breaking ambiguity, **not** permission to
choose a label-informed ordering, a sampling confidence interval, or a
new model ranking protocol. Use a fixed declared priority established
without access to held-out labels if a deployment requires exact quota.

**Independent optimality and attainability calibration.** A second
[replay](digits_quota_milp_replay.py) encodes the same problem as binary
mixed-integer linear optimization with SciPy 1.17.0 (HiGHS). Each model
has a binary case-membership variable; scores above/below the quota boundary
are fixed in/out, both sums equal 486, and one orientation of the shared
prefix imposes pairwise membership inequalities on the intersection.
Minimization and maximization are solved independently for both nested
orientations. All 20 solves across the five real 540-row rosters report
optimal integral solutions with zero reported gap; their extrema agree
exactly with the standard-library dynamic program.

The replay then constructs each of the 20 actual common priority
permutations in memory, reruns native NumPy stable confidence ordering
and scikit-learn accuracy, and confirms the selected membership and exact
objective against the receipt. It emits only bounds and verification counts
([observations](digits-quota-milp-observed.json)), not priority IDs or
label-informed choices as an evaluation policy. The independent solver
is an optional scientific calibration, not a runtime dependency of the
receipt.

```sh
OPENBLAS_NUM_THREADS=1 LOKY_MAX_CPU_COUNT=1 python -B digits_quota_milp_replay.py
```

### Top-k accuracy can change with class tie priority

[Native ONNX QDQ ranking receipt](QDQ-TOPK-RECEIPT.md): two actual engines agree with independent quantized TopK semantics while 5,887 of 19,683 deliberately boundary-heavy decisions change membership. Check conformance separately from required membership/order preservation.

[Shared-priority receipt](topk_priority_receipt.py) computes tight
minimum and maximum top-k hit counts over all **one shared class
priority** orders, rather than allow each ambiguous prediction to pick
its favorite tie break. Scores are exact named probability columns;
truth has exactly the same sample IDs. The stdlib subset DP supports
2–12 classes, up to 10,000 rows and 1 <= k < class count. A state records
the classes already assigned higher priority. When a true class is
placed, whether its boundary tie includes it is now determined.
The remaining classes can't change that decision. This counts every
possible global priority effect with 2^C states and returns actual
priority witnesses; no per-row arbitrary tie choice or model fit.

```sh
python -S -B topk_priority_receipt.py probabilities.json truth.json --k 2
```

The probability table schema is the same as the [named class column
receipt](class_probability_receipt.py); truth is a JSON object mapping
each sample ID to its original literal class label. The interval is
descriptive sensitivity for this fixed score table, not uncertainty
about future accuracy, not a recommendation to choose the best priority,
and not a claim that native library tie handling is a bug.

Native [scikit-learn 1.8.0 top-k metric](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.top_k_accuracy_score.html)
on the built-in Digits dataset: fixed stratified 540-sample test,
seed 42; 4-neighbor uniform classifier fitted once. Only class encoding
and corresponding score columns change, with class identities retained.

| k | Native high-index priority hits | Reverse encoding hits | Tight shared-order range | Loose rowwise bounds |
|---:|---:|---:|---:|---:|
| 1 | 533 | 532 | 530–535 | 530–535 |
| 2 | 536 | 535 | 535–538 | 535–539 |
| 3 | 538 | 536 | 536–540 | 536–540 |

The top-2 upper bound of 539 is not achievable under any single
priority over all ten classes (3,628,800 possible permutations).
Both DP extremum witnesses are rerun through the actual sklearn
metric and reproduce their exact counts. A three-class equal-score
control with one truth per class has loose 0–3 hits but exactly one
hit under any shared priority. The tests compare the DP with all
permutations on 45 generated small tables and all valid k values.
This helps evaluation owners report a fixed declared policy and
understand why class re-encoding alone may change a metric.

```sh
python -B digits_topk_priority_replay.py
python -S -B -m unittest test_topk_priority_receipt -v
```

[Recorded native results](digits-topk-priority-observed.json).

### Compare two classifiers under the same class priority

[Paired top-k receipt](paired_topk_priority_receipt.py) computes exact
bounds for B-minus-A hits under a **single shared class priority**.
Subtracting independent score extrema permits two incompatible tie
policies and can falsely imply a ranking reversal. The subset DP
uses signed contributions from both fixed score tables and returns
two feasible common orders, each with both classifiers' hit counts.
Probability/sample/class identities must match the same truth roster;
column orders can differ because reconciliation is by named label.

```sh
python -S -B paired_topk_priority_receipt.py a.json b.json truth.json --k 2
```

We exhaustively report a fixed experiment grid on the previous Digits
split: five uniform KNN fits (2,4,8,16,32 neighbors), all ten model pairs,
k=1,2,3, 30 comparisons. No priority-based model selection or retraining.
Eighteen comparisons admit strict reversals under the same policy;
in 24/30, separate extrema give a wider interval; five of those would
falsely imply a strict reversal that is impossible under a common policy.
All 60 extremum witnesses were actually evaluated with both fixed
score tables through sklearn's metric (120 invocations).

| A/B neighbors, k | Separate extrema | Shared attainable B−A | Finding |
|---|---:|---:|---|
| 2/4, 1 | −3…+4 | −3…+4 | real reversal |
| 4/8, 2 | −4…+2 | −2…+1 | real reversal, narrower |
| 2/4, 2 | −2…+5 | +1…+3 | apparent reversal impossible |
| 4/32, 3 | −3…+3 | −3…+3 | real reversal |

For the final example, two actual common priorities yield respectively
540 vs 537 and 536 vs 539 hits: both models' named scores stay fixed.
This is sensitivity over class-policy choices, not a p-value or
guidance to choose a priority after seeing test results. Declare the
policy independently. The result is on this fixed dataset/grid,
not a population claim. In a negative control with identical score
tables, separate extrema permit −1…+1, but the shared difference is
exactly zero for every priority. Tests also brute-force every shared
permutation for 30 small generated tables and all valid k values.

```sh
python -B digits_paired_topk_replay.py
python -S -B -m unittest test_paired_topk_priority_receipt -v
```

[All 30 native comparison records](digits-paired-topk-observed.json).

### Recompute the full real comparison grid without installing sklearn

From a source checkout, Python 3.10+ is enough:

```sh
python -S -B try_paired_topk_priority.py
```

This is not a synthetic benchmark: the included 66,353-byte
[integer vote fixture](digits-topk-votes.json) records the five
actual Digits classifier score tables for the same 540 test samples,
with original sample IDs, class labels and truth. Division by the
neighbor count reconstructs the exact probabilities losslessly
(the native exporter verifies that property). The fixture is pinned
by SHA-256:
`c7cca45b821fa832593aac85b0ca4dec3fa4343aa4a496398d59083bdddb57d9`.

The independent stdlib command recomputes all 30 shared-priority
bounds and witnesses and compares them with the previous real
native records: 18 true strict reversals, five apparent reversals
under incompatible priorities, 24 tighter common-policy intervals.
Use `--json` to inspect all 30 recomputed results.
No model fits, native metric invocations, or network calls occur
in this trial. It does not revalidate the training data or classifier
implementation. To reproduce the original forecasts, install the
pinned native dependencies listed in CI and run:

```sh
python -B export_digits_topk_votes.py
python -B digits_paired_topk_replay.py
```

The native exporter uses the built-in public sklearn Digits dataset,
2, 4, 8, 16 and 32-neighbor uniform KNN fits, the fixed seed-42 stratified split, and no external
data. No raw image features are included in the score fixture.
The native CI checks a fresh export against the frozen vote tables
as well as rerunning the actual shared-priority extrema through
sklearn's metric. The offline CI checks the one-command replay.

## Benchmark evidence: a first match is not an object-creation policy

An existing [Linger benchmark issue #2026](https://github.com/simplexai-labs/linger/issues/2026)
notes that the M7 Notes verification reads the first exact title match.
We independently evaluated just the Boolean predicate from the pinned
public revision `baa163388559024af299922798d278209efe9f49`, with a
synthetic exact-target roster; **no Notes application or user data was
accessed**. The helper source is also pinned and checked for the first
match behavior. Across 1,364 combinations (zero to four objects, two
token-presence booleans per object, two guard booleans), 126 decisions
change when order is reversed; 216 are sensitive to some ordering.
Two explicit policies are invariant: exactly one complete object or
at least one complete object. The maintainer must decide which is
appropriate for the real benchmark; this is not an upstream patch.

```sh
python -S -B object_result_policy_receipt.py approved.json observed.json --require-plan-sha256 HEX
```

The approved JSON holds `run_id`, `target_sha256`, `policy`
(`exactly_one` or `any_complete`), and `before_non_eval_count`.
The independent observation holds the same run and target, an opaque
`snapshot_id`, `coverage_complete: true`, `ui_used`,
`after_non_eval_count` and `matches`: a roster of unique
`object_id`, `has_a` and `has_b` Boolean declarations. The receipt
refuses stale identities, partial declared coverage, duplicate object
IDs, invalid types and wrong plan pins. It reports match and complete
counts, both policy results and the first-match order diagnostic.
No raw object IDs, contents, titles or token strings are printed.

This checks a **declared** complete roster, not the truth of the
observer, actual app behavior, or previously existing note contents.
Equal non-evaluation counts are not a proof of intact notes. It cannot
authorize deletion or retry.

To independently reproduce the source-predicate experiment, obtain
the two public pinned files (with the SHA-256 pins embedded in the
script) and run:

```sh
node linger_m7_order_replay.mjs macos_daily.mjs macos_fixtures.mjs
```

Only the explicitly admitted Boolean expression is executed; the
macOS suite is never imported. The Python tests also exhaust both
guard and selection policies and reverse each synthetic roster.

### Mixed-precision metric tolerances can silently pass

[pytest #15767](https://github.com/pytest-dev/pytest/issues/15767) reports
that a NumPy float16 array containing exactly 1.0 passes
`pytest.approx(1.0004)` with default tolerance on NumPy 2. A Python float
of the same observed value fails.

The [native replay](numpy_float_band_replay.py) compares 252 synthetic
finite pairs per NumPy version, varying binary16/32/64, six reference
magnitudes, seven offsets, and two relative tolerances with absolute
tolerance fixed to 10⁻¹². It runs actual pytest 9.2.0 and checks an
independent exact rational comparison of the original IEEE values.

| NumPy | dtype | rel | array false accepts (42 cases) |
|---|---|---:|---:|
| 1.26.4 | all tested | both | 0 |
| 2.5.5 | binary16 | 10⁻⁶ | 15 |
| 2.5.5 | binary16 | 10⁻⁹ | 21 |
| 2.5.5 | binary32 | 10⁻⁹ | 10 |
| 2.5.5 | remaining | tested | 0 |

No false rejects or scalar mismatches in this bounded sweep. See
[actual 1.x results](observed-numpy-float-band-v1.json) and
[actual 2.x results](observed-numpy-float-band-v2.json).

The standalone [mixed-float band receipt](mixed_float_band_receipt.py)
accepts exact finite IEEE bits in big-endian hexadecimal, not projected
decimal displays. The approved reference controls the relative/absolute
tolerance as exact decimal strings. The comparison is
`abs(actual-reference) <= max(abs(reference)*rel, abs)`,
without casting one operand into the other's dtype. A pinned independent
plan and unique row identities are required.

```json
{"schema":"ranklineage.mixed-float-band.v1","rows":[{"id":"metric-a","dtype":"binary64","bits":"3ff001a36e2eb1c4","rel":"0.000001","abs":"0.000000000001"}]}
```

The corresponding observed row has the same ID and its original dtype
and bits, e.g. `"dtype":"binary16","bits":"3c00"`.

```sh
python -S -B -m mixed_float_band_receipt approved.json observed.json --require-approved-sha256 PIN
```

Exit 0 = all within exact bounds, 1 = missing/extra/out-of-band rows,
2 = malformed or unavailable evidence, including nonfinite bit patterns.
No NumPy or pytest dependency is needed for the verifier. All 65,536
binary16 encodings are checked against an independent field formula or
explicit nonfinite refusal. The receipt is not a tolerance recommendation,
model-accuracy guarantee or recovery of precision lost before observation.

### Exact aggregate throughput at a declared gain threshold

[Linger #1972](https://github.com/simplexai-labs/linger/issues/1972)
reports a BYOK endpoint that never promotes its concurrency. A separate
isolated boundary experiment runs the actual public `AdaptiveLimit`
class at commit 6c9a28db36a3394cad64e1fa189e501288a3698c. Two identical
synthetic workloads contain two samples, fixed input/output token
counts, and durations in the ratio 11:10. Their mathematical throughput
gain is exactly 10%, so the inclusive 1.1 rule should qualify them.
Across 66,430 exact-boundary combinations, 27,189 fail the native first
probe due to floating-point evaluation; the same 27,189 cannot start
the immediate second probe. 39,241 promote after two wins. The one-ms
faster and slower grids (66,430 each) agree with the exact integer
comparison. This is an isolated synthetic class replay, not a
diagnosis of the reporter's production queue or a recommendation
to change concurrency/admission limits.

[Native report](linger-batch-gain-observed.json) uses Node24.24.0
transform of the exact pinned public source. No endpoint, model,
account or queue service is called.

```sh
python -S -B batch_gain_receipt.py metrics.json
```

Provide a JSON object with `baseline` and `trial` records each containing
nonnegative integer `samples`, `input_tokens`, `output_tokens`, `wall_ms`,
and a decimal-string `minimum_gain` such as `"1.1"`. The check requires
positive durations, at least 32 output tokens per sample and explicit
average input/output comparable within [1/2, 2]. It compares exact
rational aggregate throughput without a floating threshold, returns
0 if the threshold is met, 1 if below, 2 if metrics are invalid or
incomparable. It does not prove identical workload, latency fairness,
scheduler behavior or permission to raise concurrency.

A separate [local exact-predicate candidate](linger_batch_gain_candidate.mjs)
retains the raw output-token and wall-time observations in the baseline.
When all four metrics are safe JavaScript integers it compares integer
cross-products against the same 11/10 threshold; noninteger metrics use
the original floating path. The source pin and exact edit sites are
required. Replaying the 199,290 actual class cases against the candidate
produces zero mismatches with the integer oracle, changes only the
27,189 first-probe exact-boundary rejections, and leaves all 12 fractional
fallback controls unchanged. This does not lower the 10% threshold,
alter cooldowns, bypass overload handling or demonstrate a production
scheduler speedup.

```sh
node linger_batch_gain_candidate.mjs pinned-adaptive-limit.ts
```

[Candidate replay report](linger-batch-gain-candidate-observed.json).
The candidate applies in memory (an explicit optional second file
argument writes a new local file without overwriting). It has not been
submitted upstream; integrated repository checks and actual queue
behavior remain separate.

As an additional focused check, Vitest 4.1.9 on Node 24.24.0 ran
the exact pinned upstream `adaptive-limit.test.ts` file (6 tests).
Three new integer-threshold regressions give 2/3 passes on the original
class (only the equality case fails), then 9/9 total on the local
candidate. This is an isolated source-path test, not the upstream
repository's full required checks or a submitted patch.

### Scalar answer grading can reverse a ranking

[420 deterministic numeric/unit controls](scalar-judge-observed.json) execute
the exact pinned OpenAI knowledge-retrieval heuristic, canonicalizer and
Pydantic JudgeDecision from revision f62c5dd49955d2bc793e0a55989863dca61f1ead
(the isolated function, not retrieval or model calls). Related reports
[#13](https://github.com/openai/openai-knowledge-retrieval/issues/13) and
[#15](https://github.com/openai/openai-knowledge-retrieval/issues/15) already
document adjacent judge problems.

In this strictly synthetic typed task, substring acceptance and inconsistent
unit normalization produce 240 false passes and 60 false failures. Across
30 matched fictional tasks, system A answers and cites the exact number in
years (legacy 0/30, typed 30/30); system B pads the number with a leading
digit and cites the approved value in compact units (legacy 30/30, typed
0/30). The evidence values are independently annotated by construction.
This is not a real model leaderboard or a general natural-language judge.

Use `python -S -B scalar_answer_receipt.py approved.json observed.json`
for explicit JSON dictionaries keyed by the same item IDs. The approved
map contains scalar strings; each observed row contains `prediction` and
an independently annotated `evidence_value`. The bounded decimal + unit
alias policy does not infer evidence from free text, convert different
units, or accept unsupported prose/ambiguous answers. Exit 0 all match,
1 mismatch, 2 invalid/unavailable. Unsupported approved values are refused.

Native replay: download the three pinned files
`evals/runners/local_judge.py`, `evals/generator/canonicalize.py`, and
`evals/graders/schema.py` into a temporary folder, install Pydantic 2.13.4,
and run `python -B scalar_judge_replay.py /path/to/folder`. It verifies all
three source hashes before execution and uses no credentials or API calls.

### Real human-annotated QA slice: numeric corruption still passes

The previous synthetic controls now have a separate
[SQuAD v1.1 development-set](https://rajpurkar.github.io/SQuAD-explorer/)
replay. Of 10,570 questions, 648 meet the predeclared slice:
at least two annotations, identical positive integer answer strings,
and all annotated character offsets match the actual passage. The
dataset checksum and selected question-ID roster checksum are retained;
no questions, passages or predictions are published.

Run the same pinned upstream heuristic on each real passage and the
five fixed *synthetic answer variants* (3,240 distinct evaluations):

| Variant | Expected passes | Actual heuristic passes |
|---|---:|---:|
| Unanimous annotated answer | 648 | 648 |
| Same number with decimal .0 | 648 | 648 |
| Leading digit changes value | 0 | 648 |
| Trailing digit changes value | 0 | 648 |
| Empty answer | 0 | 648 |

Among the 648 leading-digit perturbations, 647 wrong values do not even
occur as a complete digit sequence in the real passage; all still pass.
This is a subset, not additional distinct evaluations. The independently
annotated scalar receipt has zero mismatches in this restricted slice.
The experiment assesses the scorer's response to explicit corruptions,
not a model's actual capabilities, SQuAD-wide accuracy, or a new leaderboard.
The positive integer filter deliberately excludes ambiguous text and
non-unanimous responses, and the original human answer span is the
evidence annotation.

```sh
curl -fsSL https://rajpurkar.github.io/SQuAD-explorer/dataset/dev-v1.1.json -o dev-v1.1.json
python -B squad_scalar_replay.py dev-v1.1.json /path/to/pinned/scalar-source
```
It verifies the dataset hash and all upstream source hashes. See
[squad-scalar-observed.json](squad-scalar-observed.json) for exact counts.

### Judge input can collapse distinct human questions

[OpenAI knowledge-retrieval #15](https://github.com/openai/openai-knowledge-retrieval/issues/15)
reports a missing question in local LLM-judge requests. On the same
648-question SQuAD numeric slice, the exact pinned `_llm_judge` is
executed in isolation, with a mock Responses client that captures
the actual user payload and returns a fixed fictional output. A constant
fictional system rubric replaces the loaded prompt. No provider call,
retrieval, scoring of actual answers or production model is involved.

The independent approved field-digest receipt rejects all 648 actual
requests: the question field is empty while the other three fields match.
With gold answers used as controlled predictions and the real passage
held as evidence, 31 groups contain distinct questions with identical
user payloads (largest group: four distinct questions). An idealized
projection adding the actual question eliminates all distinct-question
collisions and matches all 648 row contracts. This projection is not an
upstream patch or second real model run; two truly identical payloads
remain valid when the intended fields are themselves identical.

```sh
python -B squad_judge_request_replay.py dev-v1.1.json /path/to/pinned/scalar-source
python -S -B -m unittest test_judge_request_receipt
```
The standalone `judge_request_receipt.py` compares independently approved
row IDs with digests of four exact string fields (question, model_answer,
correct_answer, citation_text) against captured user payload objects.
The output contains counts only; missing/duplicate/unexpected rows and
changed fields fail. Exit 0 match, 1 mismatch, 2 unavailable. This is
field/association acceptance, not a judgment of answer quality or the
provider's actual interpretation. No raw dataset text is published.

### One-command judge audit: bind first, score second

```sh
python -S -B try_judge_audit.py
```

The no-install trial exercises nine actual CLI verdicts. The combined
`judge_audit.py CONTRACT CAPTURED --require-contract-sha256 SHA256` gates
every row by the independently approved request-field digests *before*
computing any numeric result. A missing, duplicated or changed request
withholds the entire numeric summary (not a misleading score on the
remaining rows). A correctly associated but numerically wrong answer
still fails. Unsupported scalar evidence is counted separately.

Each contract row contains `gold`, `evidence_value` (independently
annotated scalar value of the pinned citation), and `request_fields`
(the four expected SHA-256 string digests produced from approved fields).
The gold text must match its approved correct-answer digest. Observations
are captured row IDs and exact decoded user payloads, as in the request
receipt. The CLI requires the independently pinned contract file hash.

On the same real annotated SQuAD slice, the actual upstream mock requests
withhold all 648 scores due to missing questions. An idealized corrected
projection of gold-as-predictions passes 648, while a fully bound
deliberately corrupted leading-digit projection fails all 648. Neither
projection represents an actual model prediction or an upstream patch.
The audit cannot independently infer evidence or semantic meaning.

```sh
python -B squad_judge_request_replay.py dev-v1.1.json /path/to/pinned/scalar-source --combined
```

### Before/after compatibility matrix: three scoring objectives

A native replay of the exact existing [upstream PR #14](https://github.com/openai/openai-knowledge-retrieval/pull/14)
head `8bca91e89be998dc2f789d4ec5a30fd630e484c5` (not our PR), compared with
its base and the linked [SQuAD v1.1 official string evaluator mirror](https://github.com/allenai/bi-att-flow/blob/49004549e9a88b78c359b31481afa7792dbb3f4a/squad/evaluate-v1.1.py).
The same independently pinned 648-row human-annotated positive-integer
slice and five synthetic response variants are unchanged.

| Variant | Base heuristic pass | PR #14 pass | SQuAD EM / full token F1 | Typed numeric pass |
|---|---:|---:|---:|---:|
| Exact | 648 | 648 | 648 / 648 | 648 |
| Equivalent decimal .0 | 648 | 648 | 0 / 0 | 648 |
| Wrong leading digit | 648 | 648 | 0 / 0 | 0 |
| Wrong trailing digit | 648 | 648 | 0 / 0 | 0 |
| Empty | 648 | 0 | 0 / 0 | 0 |

The candidate actually fixes all 648 empty false passes; 1,296 added-digit
false passes remain on the typed objective. The official span scorer
normalizes both the equivalent decimal and added trailing digit to the
same string in this slice, rejecting both against the integer gold. That
is correct for its specified extractive normalization, not a defect
claim about SQuAD. A numerical-equivalence evaluation has a different
objective. The actual full span evaluator aggregates agree with the
per-row exact match/token F1 counts; neither scorer output is a live
model result. See [the native matrix](squad-scorer-matrix-observed.json).

To replay, use the pinned data/base files above plus the two pinned
source files from the links, saved locally as pr14.py and squad.py:
```sh
python -B squad_scorer_matrix.py dev-v1.1.json scalar-source pr14.py squad.py
```
The replay checks exact source hashes and roster identity. It executes
the prior/candidate heuristic ASTs with unchanged base canonicalizer
and schema; PR #14 modifies only the heuristic file and adds a test.
The span evaluator runs natively in Python against the filtered actual
dataset. No duplicate upstream PR or contribution claim.

### Existing question-passthrough candidate verified through the actual call site

[OpenAI knowledge-retrieval PR #16](https://github.com/openai/openai-knowledge-retrieval/pull/16)
already addresses the missing question. The exact head
`a2b764d86aa225e2e9b1cc6c2dbb1a9a6ff04bc5` is now tested through the actual
`run_local_judge` and its real Python ThreadPoolExecutor, not just an
idealized corrected payload. The same annotated 648-row numeric slice
excludes four rows with repeated question strings (the fictional
retrieval mock maps a unique query to its row). The first two mock
requests synchronize at a barrier to guarantee overlapping calls.

Both original and candidate return the correct question and synthetic
gold-as-prediction for all 644 rows. The independently captured request
receipt rejects every original request for an empty question; the actual
PR head matches all 644 four-field row contracts. The store, dataset loader,
retrieval, constant system prompt and Responses transport are fictional;
the source functions/threadpool and approved human question roster are
real. No model quality, merge, deployment or upstream contribution claim.

```sh
# Save the pinned PR file evals/runners/local_judge.py as pr16.py.
python -B squad_judge_pr16_replay.py dev-v1.1.json scalar-source pr16.py
```

[Exact observed baseline and candidate counts](squad-judge-pr16-observed.json).

### SDK stream layout can reverse a declared sum-of-logprobs ranking

[OpenAI Python issue #4563](https://github.com/openai/openai-python/issues/4563)
reports first-logprob duplication when a later choice is introduced.
This independent native replay measures its consequence for one explicit
experimental scoring rule (sum of the received token log probabilities).

With OpenAI Python 3.76.1 and HTTPX2 2.18.2, five fictional chunk layouts
times two channels (content and refusal) times sync/async produce twenty
actual SDK completions through mock SSE. The intended scores are
-0.5 for A and -0.375 for B. In twelve late-choice cases, final text
is unchanged but B's first logprob list is duplicated, giving -0.75;
the ranking reverses to A. The eight controls preserve both rosters and
ranking. An explicit repeated-token case proves that deduplicating by
token text or identical values cannot safely repair the result: A's two
identical entries and B's two identical entries are legitimate.

```sh
python -m pip install openai==3.76.1 httpx2==2.18.2
python -B sdk_logprob_layout_replay.py
```

[Recorded native observations](sdk-logprob-layout-observed.json) contain
per-choice occurrence counts, scores and winners. The reference traverses
the original ordered fictional wire-frame records by choice and channel,
not the SDK completion. The mock transport refuses other hosts. No model,
paid API or live endpoint is used. This is a controlled score-lineage
study, not a model ranking, production failure rate or upstream fix.

#### Verify the selected-token roster before calculating a score

The [dependency-free receiver](logprob_roster_receipt.py) compares an
independent complete selected-channel capture against a completion capture.
It matches by explicit request identity, channel, choice index and ordered
token occurrences, including UTF-8 token text, nullable token-byte array
and the canonical binary64 logprob hex string. The order of distinct
choices is presentation-only; all occurrences inside each choice remain
ordered, including legitimate duplicates.

```sh
python -S -B logprob_roster_receipt.py examples/logprob-approved.json examples/logprob-duplicated.json --require-approved-sha256 534de47ce471dbb7071728466955c1cb90433ecd83958c9085e760d399466436
python -S -B -m unittest test_logprob_roster_receipt -v
```

Expected exit 1: the example contains a duplicated occurrence; compare the
approved file against itself for exit 0. A malformed or unapproved capture
returns 2. The independently approved digest binds exact file bytes.
Reports are counts and equality flags only; no token values or scores are
printed. The twenty native SDK replay cases also exercise this receiver;
all twelve score-roster mismatches are rejected, and the eight controls
are accepted without removing legitimate repeated tokens.

Apply it before score aggregation, not as a repair or replay mechanism.
The caller must independently capture the selected channel's complete
ordered wire occurrence roster and associate it with the same response.
A declared `complete: true` is not proof that a stream ended; the tool
does not parse SSE, validate a server's identity, infer missing scores,
evaluate top-logprob alternatives, authorize dispatch or decide which
ranking metric to use. Null token bytes differ from empty bytes. Each
capture is bounded to 4 MiB, 128 choices and 50,000 token entries.

#### Use a captured raw SSE body directly

For the narrow Chat Completions `data:` SSE body format, an independent
adapter can require the terminal marker and expected finished-choice
roster before comparing selected logprobs:

```sh
python -S -B sse_logprob_receipt.py examples/logprob-wire.sse examples/logprob-wire-duplicated.json --response-id fixture --channel content --choices 2 --require-sse-sha256 fa7637f9419e513870b2ca785fd12a50cddc7e1fefea8ece786ce36274bc611e
```

This fictional example exits 1 for a duplicated selected occurrence.
It accepts LF or CRLF, comments, and joined data lines, requires the
independently declared response id/count, one finish per choice and
a blank-line-terminated `[DONE]` event. Missing terminal or choice,
unexpected response, duplicate choice, post-finish data for that
choice or data after DONE returns 2. The exact approved body hash
is checked before parsing. The adapter uses the original SSE body in
all twenty native SDK replay cases, not the SDK's parsed final snapshot.

This is deliberately not a general SSE transport or server-authenticity
check: it reads an already captured bounded UTF-8 body with no network,
checks selected token occurrences (not text tokenization, alternative
logprobs, HTTP status, finish reason semantics or actual remote effects),
and returns counts rather than token content. The caller must supply
an independently observed response identity, expected choice count and
source body. Do not treat a self-generated capture as independent proof.

## Retrieval: relevant chunks do not imply distinct-document coverage

In retrieval-augmented workflows, repeated windows from one document
can consume the first K returned chunk slots. In a real sklearn 1.8.0
TF-IDF/cosine retrieval experiment on a fictional maintenance corpus,
the relevant source roster is the same three documents, A/B/C, and
the query is unchanged. Only the number of identical chunks from
source A varies. The vectorizer and ranking run natively for each case,
with deterministic chunk-ID tie ordering.

| Copies of source A | Relevant chunks among first 3 | Distinct relevant source recall among first 3 chunks | First 3 distinct sources from full ranking |
| --- | ---: | ---: | ---: |
| 1 | 3/3 | 3/3 | 3/3 |
| 2 | 3/3 | 2/3 | 3/3 |
| 4 | 3/3 | 1/3 | 3/3 |
| 8 | 3/3 | 1/3 | 3/3 |

When only the first three chunk results are delivered in the last
three cases, evidence is insufficient for a three-distinct-document
budget; the receipt does not invent that recall.

```sh
python -m pip install scikit-learn==1.8.0
python -B retrieval_document_replay.py
python -S -B retrieval_document_receipt.py approved.json observed.json --require-approved-sha256 APPROVED_SHA256
```

The approved contract contains `k`, `chunks` (unique chunk ID and
source ID) and `queries` (unique query ID and relevant source IDs).
The observed object contains a `queries` array, each with the
matching ID and ordered `ranked_chunk_ids`. Pin the independent
ground truth before inspecting candidates. The report retains only
ordinal counts and exact rational recall; the two retrieval budgets
are separately qualified. Invalid/missing identities and repeated
chunk IDs fail closed. Exit 0 means budgets have adequate evidence,
not that the quality score is high; 1 means at least one budget
is incomplete, 2 evidence invalid. Neither a universal deduplication
policy nor retrieval quality for any external benchmark is claimed.
No live model, corpus, or service was accessed. This is a native
synthetic workload, not a claim about document relevance judgments.

### Multiclass macro ROC-AUC receipt

[Aggregation review](MULTICLASS-AUC-RECEIPT.md): 44 native held-out controls, 27 differ under OvR/OvO despite unchanged predictions and cohort.

### Weighted binary ROC-AUC receipt

[Weights and ranking replay](WEIGHTED-AUC-RECEIPT.md): 760 native held-out
evaluations across every Digits target, four strict pairwise ranking
reversals in the local run; exact weighted pair oracle and integer row
replication independently agree with sklearn.

### ONNX reduction axes and no-op intent

[Native reduction replay](REDUCE-AXES-RECEIPT.md): 96 tiny synthetic
ONNX graphs, 192 CPU runtime evaluations with optimizations off/on,
independent exact shapes/values and NumPy controls.

### ONNX Softmax version migration

[Native migration receipt](SOFTMAX-MIGRATION-RECEIPT.md): 90 CPU runs,
8/15 naive opset changes alter probabilities with all output shapes
unchanged; official conversion preserves the tested original semantics.

### Nearest-resize sampling after an opset migration

[Native legacy resize receipt](RESIZE-LEGACY-RECEIPT.md): five of nine actual converted coordinate rosters differ despite matching shapes; explicit per-axis sampling preserves all nine tested synthetic inputs.

### Forecast percentage denominators
[Exact percentage-error roster receipt](PERCENTAGE-ERROR-RECEIPT.md):
108 synthetic metric comparisons, plus 24 from actual held-out regression
predictions; 2 of 4 real-data splits reverse the selected winner when
switching between nonzero MAPE and all-row WAPE. No model substitution. Run `python -S -B try_percentage_error.py` to replay one captured native split without installing or fitting models.

[Regression feature-unit invariance](UNIT-INVARIANCE-RECEIPT.md): 168 native fits of a full-rank design and six collinear controls distinguish correct held-out predictions from rank truncation.

- [Graphical-lasso objective convention](GRAPHICAL-OBJECTIVE-RECEIPT.md): pin the declared mathematical objective rather than treating all reported costs as comparable.

## Full least-angle regression endpoint

[Independent full-path OLS endpoint acceptance](LARS-ENDPOINT-RECEIPT.md): 384 actual fits across two versions, full-rank synthetic controls, separate normal-equation and prediction acceptance.
