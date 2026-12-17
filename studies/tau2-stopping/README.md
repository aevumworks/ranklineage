# Historical tau²-Bench: a stopping replay on already-recorded results

This offline reproduction audits [six pinned public tau²-Bench results](https://github.com/sierra-research/tau2-bench/tree/ac0d50e8897c12788a52b16cf57cc1d148715637/data/tau2/results/final).
It includes historical Claude 3.7 Sonnet, GPT-4.1 and o4-mini with the same
GPT-4.1 user-model configuration. A full score counts tasks for which all four
recorded rewards equal exactly 1; the matched denominators are 50 airline
tasks and 114 retail tasks. This is not a live leaderboard reproduction.

| Benchmark | Claude 3.7 Sonnet | GPT-4.1 | o4-mini |
| --- | ---: | ---: | ---: |
| Airline | 18/50 | 20/50 | 19/50 |
| Retail | 68/114 | 60/114 | 52/114 |

Each pair and held-out rotation starts with three already-observed rounds.
A task with a non-1 among those rounds cannot pass all four. Among the rest,
the lower bound is the observed all-four pass count, and the upper bound
adds every viable task not yet opened. Stop only when one lower bound is
strictly greater than the opposing upper bound. Overlapping bounds, including
equality at the boundary, cannot certify a distinct winner. At exhaustion,
exact ties remain ties. A close synthetic control shows that the rule can
require all the remaining reads; it does not manufacture any saving.

Across two domains × three model pairs × four held-out rotations, both
orders matched the exact full-panel winner in all 24 comparisons. The 24
replays reuse underlying data; they are not independent samples.

| Scope (marginal reads of one hidden round) | Every held-out cell | Direct filtered baseline | Task-first interleave | Largest-upper-bound model block first |
| --- | ---: | ---: | ---: | ---: |
| Retail, held-out fourth round only | 684 | 398 | 349 | 210 |
| Retail, all four held-out rotations | 2736 | 1578 | 1386 | 822 |
| Airline, all four held-out rotations | 1200 | 486 | 478 | 359 |

The task-first order was recorded before this replay inspected outcomes
([protocol](PREREGISTERED.md)). The block order is an explicitly exploratory
reconstruction: choose the model with more viable tasks first (ties lexical);
within a block use numeric task order, then a lexical fallback. It does not
use hidden rewards to choose the order. It reproduces 398→210 at the
specified rotation, but it is not an assertion about which order a prior
report used. Block ordering can also be worse on an individual pair: it
needed 43 rather than 42 reads for GPT-4.1 vs o4-mini on airline's first
held-out round. The
bounds certify a result for the fixed observed panel, not a future model
winner or a new stopping theorem.

The units are independent logical lookups **after the other three rounds are
already observed**. Direct filtering already avoids cells that cannot
change pass-all-four. Summing across comparisons counts some underlying
outcomes repeatedly; these totals are not unique judgments, API/model
calls, annotator work, dollars, or measured storage/compute savings. The
offline replay hashes and parses all six inputs; it does not reduce download
or parse cost and does not rehost the trajectory contents.

## Reproduce

### Quick check: bundled reports only

From the repository root, using Python 3.10+ (standard library only):

    python3 -B studies/tau2-stopping/certificate_size.py

This checks the bundled aggregate reports without downloading trajectories.
In each of the eight strict top-1 scopes, both orders have the same minimum
sufficient subset **within the observations that order acquired**. The minima
sum to 356 for each order, although the two orders acquired 976 and 431 reads.
Look for `size` and `unique_reads` under `totals` in the output. This does not
verify the individual observations against the original inputs or establish
a minimum for an adaptive strategy.

### Full replay: pinned raw inputs

Run from this study directory. Download the listed raw inputs
once into a directory outside this release and keep their original names
(about 95 MB total); the replay validates every source Git blob hash.

    python3 -B replay.py --sources
    python3 -B replay.py PATH_TO_SIX_FILES | diff -u observed.json -
    python3 -B -m unittest -v

Only binary exact-1 flags are used, from the public reward fields.
The report contains only aggregate results and proof bounds; original
task instructions, conversations, API payloads and trajectory files are not
part of this package.

## One roster winner, unique held-out reads

The pair workloads above double-count a lookup when more than one pair uses
it. The [roster protocol](TOP1-PROTOCOL.md) instead asks one strict top-1
question across all three models. Certify a model only when its lower
bound exceeds every other model's upper bound. The full panel agrees in
all eight domain/held-out scopes, with no ties in these data. Synthetic
controls check tied leaders (no certificate), a close race that consumes
all eligible reads, and different pair and roster winners.

| Scope | Direct filtered unique reads | Top-1, task-first | Top-1, largest-upper first | All pairs cached, task-first | All pairs cached, largest-upper first |
| --- | ---: | ---: | ---: | ---: | ---: |
| Airline, all four rotations | 243 | 239 | 147 | 243 | 213 |
| Retail, all four rotations | 789 | 737 | 284 | 718 | 567 |
| Both domains | 1,032 | 976 | 431 | 961 | 780 |
| Retail, fourth repetition hidden | 199 | 183 | 70 | 179 | 146 |

The last two columns answer **all three pair questions**, not merely top-1;
they share a held-out result cache within each scope. Because they follow
different schedules, even the broader cached-pair workload can use fewer
reads in one order. These are replayed protocol totals, not estimates of
optimal query complexity or financial/model costs. The lookup identity
includes the domain, model, task and hidden repetition. The other three
outcomes are assumed available, and the script still hashes and parses all
six files ahead of the audit.

From this study directory, using the same six source files:

    python3 -B top1_replay.py PATH_TO_SIX_FILES | diff -u top1-observed.json -
    python3 -B -m unittest -v
