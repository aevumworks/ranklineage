# The same suite ID and case IDs do not establish the same benchmark

The [RSIGames-Play evaluation guide](https://github.com/Coolnextai/RSIGames-Play/blob/4f9f78eb2dea85fbed13e895841d8392124c0e41/docs/evaluation.md)
requires fixing starting conditions, task list and budgets before
evaluating. The historical general [scorer](https://github.com/Coolnextai/RSIGames-Play/blob/4f9f78eb2dea85fbed13e895841d8392124c0e41/benchmarks/score.py)
accepts episode records sharing its suite ID and validates their case
IDs and budgets. This is a caller-side declaration receipt, not a
change to the upstream score formula or a leaderboard submission.

The pinned actual scorer runs on two invented successful configurations,
each with identical result bytes across four suite variants. Approving
reference actions (2,8) versus (8,2) reverses the ranking without changing
the suite ID, result bytes, either case ID, or either paired outcome.
Changing a declared reset seed is invisible to the scorer's total.

| Suite declaration | A total | B total | Paired case count | Receipt |
| --- | ---: | ---: | ---: | --- |
| Approved | 100 | 94.375 | 2 | match |
| Same declarations, reversed case order | 100 | 94.375 | 2 | match |
| Reference actions swapped | 94.375 | 100 | 2 | different |
| Reset seed changed | 100 | 94.375 | 2 | different |

This is not an upstream defect claim: fixing the approved suite is the
caller responsibility. The independent receipt compares whole ordinary
case declarations indexed by exact case ID, with all other top-level
declarations retained. It preserves nested JSON object/list structure,
string identity, integer values and boolean/number type distinction.
Non-integer numeric metadata, excessive inputs and ambiguous duplicate
members or case IDs refuse. Case order alone is outside the scope;
run order, outcome authenticity, applied reset and actual execution
are not established.

```sh
python -S -B suite_declaration_receipt.py approved.json received.json --require-approved-sha256 APPROVED_SHA256
python -S -B -m unittest test_suite_declaration_receipt -v
curl -fsSL https://raw.githubusercontent.com/Coolnextai/RSIGames-Play/4f9f78eb2dea85fbed13e895841d8392124c0e41/benchmarks/score.py -o pinned-score.py
python -S -B rsigames_suite_replay.py pinned-score.py
```

Exit 0 match, 1 declaration mismatch, 2 unavailable or malformed.
Retain the independently approved raw SHA-256. Results are redacted
field/count differences, not copied suite content.
[Verified fictional observations](rsigames-suite-observed.json).
