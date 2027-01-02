# RankLineage

[Portable factorial prior comparison](FACTORIAL-PRIOR-COMPARE.md): compare exact sensitivity rank reversals for the same evaluated grid under approved priors. No extra dependencies.
[Exact odd-root interval](ODD-ROOT-INTERVAL.md): distinguish real roots from the real domain of a principal power, with exact rational endpoints.

[Exact spectral cut receipt](SPECTRAL-CUT-RECEIPT.md): converged eigenpairs may still omit a requested largest value; independently count eigenvalues above a certified guard.

**Did the model improve, or did the way you measured it change?**

RankLineage is a collection of independently reproducible acceptance checks for
evaluation pipelines, numerical outputs and leaderboard comparisons. It checks
approved input rosters, formulas and output evidence before accepting a score.

[![Offline receipts](https://github.com/aevumworks/ranklineage/actions/workflows/offline.yml/badge.svg)](https://github.com/aevumworks/ranklineage/actions/workflows/offline.yml)

[Repeated resampling-block receipt](RESAMPLE-BLOCK-RECEIPT.md): distinguish actual distinct worker evidence from copied bootstrap draws.

[Temporal split receipt](TEMPORAL-SPLIT-RECEIPT.md): audit actual fold IDs for label availability and elapsed-time gap independently of a row-based split.

[Public sunspots forecasting experiment](SUNSPOTS-AVAILABILITY-EXPERIMENT.md): 120 actual model fits and independently recomputed MAEs on identical test rosters.

[Page roster receipt](PAGE-ROSTER-RECEIPT.md): verify complete ordered page identities despite correct declared totals; actual many-to-many ORM pagination controls.

## Try it offline

Python 3.10+ is enough for the following examples. Download the
[source ZIP](https://github.com/aevumworks/RankLineage/archive/refs/heads/main.zip),
extract it, and run in that directory. No model API, GPU or extra package is
needed for these receipts.

### 1. Explain a changed leaderboard

```sh
python -S -B rankdiff.py examples/old.csv examples/new.csv
```

The four existing scores are unchanged, but a change of aggregation formula
moves A ahead of B; adding C changes the eligible winner. The report separates
the score, formula and roster effects. [Full example](REFERENCE.md#try-it-offline).

### 2. Validate several statistical outputs at once

```sh
python -S -B statistics_batch_receipt.py examples/statistics-batch/plan.json examples/statistics-batch/matching.json --require-plan-sha256 22952052ffc278c5f0fef4f18fd085e3fe2ff48947a7b793a4cb5f3323a67f11
```

The matching fixture passes rolling variance, labeled covariance and grouped
permutation checks. Replace `matching.json` with `mismatching.json` to see
all three discrepancies and exit 1. [Plan and output formats](STATISTICS-BATCH-RECEIPT.md).

### 3. Audit real captured model-runtime output

```sh
python -S -B try_operator_receipts.py
```

This rechecks captured ONNX pooling and attention results using independent
receipts. It does not execute the model runtime itself.
[Observed ONNX evidence](OPERATOR-RECEIPTS-DEMO.md).

## Choose a check
[Large leaderboard count-only mode](RANK-ORDER-COUNTS.md) reports exact pair reversals and ties without enumerating every pair.

| What you need to validate | Start here |
|---|---|
| Queue-selected links match, but user bookkeeping roster changes | [Queue owner receipt](QUEUE-OWNER-RECEIPT.md) |
| Citation score changes when future citations are added | [Exact citation-window receipt](CITATION-WINDOW-RECEIPT.md) |
| Binned extrema hide missing measurements | [Explicit missing-value policy](BIN-EXTREMA-RECEIPT.md) |
| Passing test report omits explicit lifecycle steps | [Playwright step receipt](PLAYWRIGHT-STEP-RECEIPT.md) |
| Latency statistics use inconsistent physical units | [Exact latency benchmark receipt](LATENCY-REPORT-RECEIPT.md) |
| Quantitative image overlap changes with integer dtype | [Exact masked Manders overlap receipt](MANDERS-OVERLAP-RECEIPT.md) |
| Changed ranking, aggregation or roster | [Leaderboard comparison](REFERENCE.md#compare-your-own-snapshots) |
| Train/test overlap | [Exact feature overlap](REFERENCE.md#exact-feature-overlap-can-change-which-model-wins) |
| Probability column identity | [Class probability acceptance](REFERENCE.md#bind-probability-scores-to-class-identity-before-ranking) |
| Spreadsheet export corrupts model sample IDs without changing joined row count | [Spreadsheet evaluation identity](SPREADSHEET-EVALUATION-RECEIPT.md) |
| Statistical results | [Batch numerical checks](STATISTICS-BATCH-RECEIPT.md) · [Captured native studies](STATISTICAL-EVIDENCE-TRIAL.md) |
| Missing rolling degrees of freedom | [Rolling variance](ROLLING-VARIANCE-RECEIPT.md) |
| Different coordinate/weight rosters | [Labeled covariance](LABELED-COVARIANCE-RECEIPT.md) |
| Group membership after a permutation | [Grouped permutation](GROUPED-PERMUTATION-RECEIPT.md) |
| Many thresholds on one clustering tree | [Strict cluster-count sweep](THRESHOLD-TREE-RECEIPT.md#query-many-strict-cuts-of-one-approved-tree) |
| Sparse weighted feature quantiles | [Exact sparse inverse-CDF](SPARSE-WEIGHTED-QUANTILE.md) |
| Sharded Top-K selection | [Quota receipt](NULLABLE-TOPK-RECEIPT.md) |
| ONNX operator outputs | [Operator receipts](OPERATOR-RECEIPTS-DEMO.md) |

## Research and reproducibility

The [complete research reference](REFERENCE.md) preserves the original case
studies, exact commands, numerical observations and limitations. Individual
studies pin their native library versions and provide runnable replay scripts.
The offline examples are not a claim of live model performance or a guarantee
that a producer used the intended inputs.

```sh
python -S -B -m unittest discover
```

Run the hosted offline checks on Linux and Windows; native dependency studies
are covered by separate workflows. A receipt's own specification determines
its scope and exit codes. Use independently approved reference evidence, not
an unverified producer output as ground truth.

[MIT License](LICENSE)

[Ring lattice swap monotonicity](LATTICE-TRACE-RECEIPT.md) · verify exact legal edge swaps and their independently measured distance change.

- [Finite range slice receipt](FINITE-RANGE-SLICE-RECEIPT.md): exact cardinality and slice identity for huge integer progressions, without enumerating samples.

- [Progression overlap receipt](PROGRESSION-OVERLAP-RECEIPT.md): exact common cardinality and disjointness for finite integer partitions without enumerating rows.

- [Exact one-sided binomial interval receipt](BINOMIAL-INTERVAL-RECEIPT.md): independently validate directional Clopper–Pearson bounds against an approved count and alternative.

- [Explicit full/half Fourier energy receipt](SPECTRAL-ENERGY-RECEIPT.md): original shape and Nyquist-aware weighting checked against an independent integer raster.

- [Stage-roster sensitivity](STAGE-ROSTER-RECEIPT.md): remove each whole task equally across models and preserve exact paired changes and competition ranks.

[Exact duplicate-column power transformation](POWER-COLUMN-REUSE.md): compact exact byte-identical feature columns for fitting and restore the complete lambda/output roster.

[Position-based causal labels](CAUSAL-LABEL-RECEIPT.md): explicit padded token supervision; native collator EOS/PAD alias controls.

- [Mixed-dtype Spearman rank receipt](SPEARMAN-RANK-RECEIPT.md): preserve exact rank order before coefficient calculation.
