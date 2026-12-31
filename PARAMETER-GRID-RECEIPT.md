# Index identity for reproducible parameter sweeps

A parameter sweep can preserve its advertised size yet associate an experiment
with a different parameter set if its lookup index is interpreted incorrectly.
Motivation: [scikit-learn #35857](https://github.com/scikit-learn/scikit-learn/issues/35857),
which is awaiting triage. No upstream change is claimed.

An independent mixed-radix lookup normalizes a negative index once against the
whole ordered list of grid blocks, validates the range, then selects a block
and a Cartesian coordinate using the sorted parameter keys. It does not
materialize the Cartesian product for a lookup. For bounded synthetic cases
we independently enumerate the Cartesian product to check both the selected
value and expected error outcome. Native iteration is separately verified.

Two released native scikit-learn versions (1.8.0 and 1.9.1) produced identical
results across 258 synthetic grids, including empty blocks, multiple blocks,
multi-axis grids, literal strings, integers, booleans and null:

| Index category | Per-version comparisons | Wrong native results |
|---|---:|---:|
| Valid nonnegative | 1,573 | 0 |
| Valid negative | 1,573 | 1,209 |
| Too negative | 516 | 510 returned a value instead of raising |
| Too high | 516 | 0 |

The independent receipt agreed with an enumerated oracle on all 8,356 native
comparisons, rejecting 3,438 incorrect results. The simple direct lookup
also passes an isolated 30-axis, 3^30-combination plan test without expanding
the product. The receipt checks exact literal types/values and the distinct
out-of-range outcome; it does not train a model or optimize a search.

Run `python -S -B -m unittest test_parameter_grid_receipt` for the offline
receipt tests or, with the desired scikit-learn release installed,
`python -B parameter_grid_replay.py` for native evidence. Only finite lists
of literal string/integer/boolean/null values and string keys are supported;
NumPy arrays, floating-point parameter values and arbitrary objects are
outside the receipt. Duplicate grid combinations are allowed, as their index
positions are meaningful. The approved grid and order must be supplied
independently, not reconstructed from reported results.

## Validate an actual experiment index ledger

The standard-library file adapter compares a separately pinned JSON plan
with an observed lookup roster. The plan contains `grid` and `queries`:
each query has a unique string `id` and integer `index`. Observations have
the same unique ID and either `{"status":"returned","value":{...}}` or
`{"status":"out-of-range","value":null}`. Reordering does not affect the
verdict, but missing IDs, unexpected IDs, wrong values and wrong returned
status do. Duplicate evidence IDs are unavailable, not silently deduplicated.

```sh
python -S -B parameter_grid_file_review.py plan.json observed.json --plan-sha256 APPROVED_DIGEST
```

Exit 0 matches, 1 differs, 2 unavailable/invalid. Maximum 2 MiB per JSON
and 4,096 lookup queries; no model fitting, no Cartesian grid expansion,
no installation and no change to original files. The direct large-grid
check covers 3^30 possible combinations with two queries. The file tests
also cover stale source pin, Chinese/space filenames, missing and wrong
returned values.

## Try real native evidence without installing scikit-learn

Run `python -S -B try_parameter_grid.py` from this checkout. Two pinned
captures contain the actual direct lookup results for the same seven-point
ordered sweep on scikit-learn 1.8.0 and 1.9.1. The tool checks 16 query IDs
per version, rejecting all nine wrong negative-index results (including
two out-of-range queries), while an enumerated independent control passes.
A reversed ledger also passes; missing, extra, duplicate and stale-plan
controls distinguish a discrepancy from unavailable evidence. Eight actual
CLI invocations leave the input files unchanged. The replay itself does
not execute either native producer. With the selected native version
installed, `python -B parameter_grid_native_trial.py` regenerates the
matching JSON capture.
