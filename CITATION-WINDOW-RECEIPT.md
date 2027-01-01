# Scientific citation disruption metrics need an explicit time window

[NetworkX #9185](https://github.com/networkx/networkx/issues/9185) discusses the CD index denominator time cutoff and the ambiguous treatment of same-year timestamps. The reporter has a proposed fix. This independent receipt explicitly selects a policy rather than claiming every implementation must use one.

For an approved directed unweighted citation graph (edge `[citing,cited]`), bounded integer timestamps, focal node, cutoff and `include_same_time`, count eligible forward citations to the focal node only, both focal and its references, or references only. Apply the same explicit cutoff to all three categories; the lower bound is strictly later unless `include_same_time` is true. Exclude the focal node itself. The exact score is `(focal_only - both) / eligible_union_count`; a zero denominator is undefined. Compare actual rounded two-decimal score (or null for undefined) within half a cent. Category membership and excluded IDs are returned separately. This does not infer publication ordering within a coarse timestamp, or support weighted graphs or causal claims about research quality.

```sh
python -S -B citation_window_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_citation_window_receipt
```

Plan fields: `times` (node ID→integer timestamp), `edges` (ordered pairs), `focal`, `cutoff`, `include_same_time`. Observation: `{"score":"1.00"}` or `{"score":null}`. Exit 0 matches stated metric, 1 discrepancy, 2 evidence unavailable. Inputs are untouched.

Actual NetworkX 3.6.1 and 3.7 each used 64 synthetic graphs/policy comparisons across eligible and out-of-window future and reference-only earlier citations, mixed focal/prior roles, inclusive versus strict lower boundary. Per version 14 comparisons disagreed (nine strict, five inclusive); the captures include exact category rosters in the reproducible ordered-row digest. These results describe an explicit policy discrepancy, not an assertion that all real citation datasets have this problem.

```sh
python -m pip install networkx==3.7
python -B citation_window_native.py
```

[3.6.1 capture](citation-361.json), [3.7 capture](citation-37.json).

## Audit a series of horizons together

Researchers commonly report multiple windows for the same focal paper.
The batch receipt validates one approved graph and determines the three
forward-citation categories once at the largest requested horizon.
Sorted category time lists then answer independent strict or inclusive
cutoffs using binary searches. It returns category **counts**, the exact
fraction (or null), the observed row and status per query; it intentionally
does not materialize individual membership rosters for every horizon.
The original command above still returns the full membership for one
window. The metric and unweighted scope remain unchanged.

An independently approved `plan.json` can contain up to 1,024 queries:

```json
{"times":{"p":2019,"f":2020,"a":2020,"b":2021},
 "edges":[["f","p"],["a","p"],["b","f"]],
 "focal":"f","queries":[
   {"id":"strict","cutoff":2021,"include_same_time":false},
   {"id":"inclusive","cutoff":2021,"include_same_time":true}]}
```

An independently measured `actual.json` must provide the category counts
and score for each query ID, without recreating its observations from
the reference:

```json
{"rows":[
 {"id":"strict","focal_only":1,"both":0,"prior_only":0,"score":"1.00"},
 {"id":"inclusive","focal_only":1,"both":0,"prior_only":1,"score":"0.50"}]}
```

```sh
python -S -B citation_horizon_batch.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_citation_horizon_batch
python -S -B citation_horizon_batch_benchmark.py
```

Order of observation rows does not matter; duplicate IDs are invalid.
Missing/extra IDs, a different count even when the score is unchanged,
and a wrong rounded score are reported. The denominator-zero case
requires null. Exit 0 matches, 1 differs, 2 unavailable or invalid.
The two input files remain unchanged.

Forty seeded 26-node graphs with 20 mixed cutoff queries each yielded
800 exact count/fraction comparisons against the separate existing
single-window reference. A 5,003-node, 6,668-edge invented graph
with 512 queries gave identical rows; one measured local run took
4.300 seconds for repeated single-window oracle calls, compared with
0.00918 seconds for the batch computation (~468x). This is one
benchmark of a repeated-query workload, not a universal speedup or
memory guarantee. The new benchmark does not imply a NetworkX upstream
fix; its native observations remain the separately pinned replays above.
