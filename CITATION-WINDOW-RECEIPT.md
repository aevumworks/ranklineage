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
