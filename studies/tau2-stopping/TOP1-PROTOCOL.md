# Unique marginal reads for one strict roster winner

The paired replay intentionally sums distinct hypothetical workloads. Here
freeze the same six pinned trajectories, two separate domains and four
one-hidden-repetition rotations, but ask one question per scope: can a
single model be certified strictly superior to **every** other model?

Use the same liveness filter, exact-1 success and task-order definitions
as the pair replay. Reuse both order rules without tuning: task then model,
and largest initial upper bound first with lexical roster ties then task.
No hidden value can inform the initial order. Check strict lower > every
other upper after each reveal. Exact top ties leave no strict winner.
Score each decision against the independently fully observed panel.

The comparator is exhaustive filtered **unique** reads across the roster.
A separate control replays all three earlier pairwise questions through a
shared cache. Each pair starts with only its three-round knowledge; a
previously cached fourth result is free when its existing order reaches the
same cell. Report unique and logical counts separately. This cache control
asks more questions than the roster top-1 and is not a time/cost comparator.

Unit: one (domain, model, task, held-out repetition) result. Other three
rounds are assumed already observed. The offline parser still reads all
source files. The scopes reuse outcomes as free inputs and are not
independent statistical samples. No model, API or annotator cost estimates.

## Audit the minimum size of a proof after acquisition

A leaderboard maintainer can ask two different questions: how many results
were read before stopping, and how many of those acquired results are
sufficient to establish the same strict winner. Replay the latter arithmetic
from the bundled reports without downloading any trajectories:

```sh
python3 -B studies/tau2-stopping/certificate_size.py
```

Across the same eight overlapping historical scopes:

| Reveal order | Acquired reads | Minimum sufficient subset size |
| --- | ---: | ---: |
| Largest initial upper bound first | 431 | 356 |
| Task-first interleave | 976 | 356 |

For example, in Retail with zero-based holdout 3, the rivals' initial limits
are 65 and 61. The block-first order reads 70 results and can certify the
winner with 66 winner successes. Interleave reads 183 results and can use
62 winner successes and four failures for the rival with initial limit 65.
Removing one of those four failures permits a 62–62 tie in the reduced proof.
These are different evidence compositions at the same minimum size.

The checker joins the two published aggregate reports and checks source pins,
scope coverage, per-model bounds and read arithmetic. Keeping `k` winner
successes requires at least `max(0, initial_rival_upper − k + 1)` acquired
failures per rival. Any smaller subset admits a tie or another winner when
unknown bits are filled adversarially. Equal proof sizes do not validate
individual result IDs, authenticate the published rewards, or imply that either
order could have stopped after 356 reads. They do not measure calls, time or
cost. The three other repetitions are treated as given, not independent.
