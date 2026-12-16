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
