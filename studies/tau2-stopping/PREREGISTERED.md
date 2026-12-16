# Historical tau²-Bench stopping replay protocol

Freeze before examining outcome data. Cohort: historical Claude 3.7 Sonnet,
GPT-4.1 and o4-mini entries for airline and retail at
sierra-research/tau2-bench commit ac0d50e8897c12788a52b16cf57cc1d148715637,
default setting and GPT-4.1 user model, four repetitions each. Require exact
shared task keys and exactly one reward per repetition. No task exclusions,
pooling domains, model reruns, or reveal-order optimization.

One task is a pass only when every repetition has recorded reward exactly 1.
For each domain and pair, evaluate each of the four rotations of the held-out
repetition. The other three are already known by design; see units below.
Before any held-out reads, discard candidates with a known non-1. Visit eligible
held-out cells by numeric task ID ascending (fallback lexical, raw ID breaks
numeric ties), then lexicographic model ID. No reward information changes order.
Lower bound counts revealed completed passes; upper adds unrevealed candidates.
Stop and certify only if a model's lower bound exceeds the other model's upper
bound. Equality does not establish a distinct winner. On exhaustion keep exact
ties as ties, with no distinct winner. Compare all 24 decision rows to the full
binary-reward replay on the same cohort. Always list certificates and ties.

Budget 1: every pair's all-task held-out cells only. Budget 2 (direct
conservative): all still-live held-out cells after eliminating known failed
tasks from the three available rounds. Budget 3: actual eligible held-out
cells revealed by the ordered stopping rule. Sum within runs and disclose
overlap: budgets are separate logical reads per comparison, not deduplicated
files/models, model calls, annotations, or measures of money or CPU savings.
The 24 rows reuse underlying trajectories and are not independent samples.

Expected scope: historical complete aggregates, not a guarantee about future
model trials, underlying task quality or reliability intervals. Freeze a close
race or tie negative control. Report actual numbers without forcing a
previous aggregate from an unavailable reveal schedule.
