# Audit the cut, not just the number of clusters

[scikit-learn #35911](https://github.com/scikit-learn/scikit-learn/issues/35911)
reports a surprising result in Ward clustering with path connectivity: a merge
height can decrease, so the number of heights at or above a threshold is not
enough to determine the permitted flat partition.

An approved full tree can be checked independently. A retained subtree must
have *every* internal merge strictly below the approved threshold; a merge
equal to the threshold is excluded. The receipt validates the topology,
computes admissibility bottom-up and emits the maximal permissible clusters.
It visits the tree iteratively, including highly unbalanced trees, with
memory linear in leaf count. Cluster labels and ordering do not affect the
comparison; missing/repeated/unknown leaves cannot silently match.

Two versions of native scikit-learn (1.8.0 and 1.9.1) were measured with
33 small synthetic data sets and each of path connectivity and no connectivity.
Every tree was stable across its tested thresholds. In each version 18 of 33
path trees exhibited a decreasing height. Of 386 path threshold fits, 53
had a different flat partition from the strict subtree cut. All 363
unrestricted fits agreed. Separate SciPy distance cuts with the threshold
moved down one representable binary64 value agreed in all 749 cases per version.
The finite fixture does not estimate real-world incidence.

Run:
```sh
python -S -B -m unittest test_threshold_tree_receipt -v
python -B ward_threshold_replay.py
```
The second command requires the numerical packages. The first needs only
Python. To review your own output use an independently approved plan:
```json
{"leaf_ids":["a","b","c"],"merges":[{"children":[0,1],"distance_hex":"0x1.0000000000000p+0"},{"children":[2,3],"distance_hex":"0x1.0000000000000p-1"}],"threshold_hex":"0x1.0000000000000p+0"}
```
Internal nodes start at the leaf count, and each merge consumes two active
children. Distances and threshold are canonical finite nonnegative binary64
hex strings. The expected output is `[["a"],["b"],["c"]]`.
```sh
python -S -B threshold_tree_receipt.py plan.json observed.json --plan-sha256 APPROVED_DIGEST
```
Exit 0 matches, 1 differs, 2 invalid or unavailable evidence. This verifies
only the threshold cut of an already approved tree, not the input geometry,
the connectivity construction, the distances or an estimator's training
procedure. No upstream patch is implied.

## Query many strict cuts of one approved tree

For screening candidate thresholds before reviewing their full cluster
memberships, `threshold_tree_sweep.py` extracts each internal node's
effective height (the maximum merge height in that subtree). Every
internal node whose effective height is strictly below the threshold
represents one valid merge, reducing the number of components by one.
Sorting these effective heights once allows every threshold to be
answered with a binary search; equal heights are excluded by the
strict cutoff. Unlike counting raw merge distances, it handles height
inversions without accepting blocked descendants.

Use a separately approved JSON list of canonical nonnegative binary64
hex threshold strings (up to 100,000, retaining the requested order
and duplicates) and the approved full tree:

```sh
python -S -B threshold_tree_sweep.py plan.json thresholds.json --plan-sha256 TREE_DIGEST --thresholds-sha256 THRESHOLDS_DIGEST
python -S -B -m unittest test_threshold_tree_sweep
```

The tree is validated once in linear memory, then sorting takes
O(n log n) and each count query O(log n). The result is **cluster
counts only**, not evidence of descendant membership; use the full
partition receipt above for selected thresholds. The actual native
Ward replay now checks the batch counts against an independent
per-threshold cut in all 749 cases per version. This is not a new
estimator or a change to scikit-learn training.

A synthetic 20,000-leaf nonmonotone chain and 128 thresholds produced
identical counts compared with repeated full partition calculations.
In the first local three-run alternating timing, the previous repeated
partition approach took 7.451 s median, versus 0.0393 s for the
counts-only sweep (about 189×). This is a threshold-count workload,
not a speedup for full membership extraction or model fitting.
Use `python -S -B benchmark_threshold_tree_sweep.py` to reproduce
both a chain and a balanced-tree workload. Timings vary; verify the
answers rather than using timing as an acceptance threshold.

The [recorded second run](threshold-tree-sweep-observed.json) measured
7.510 → 0.0384 s for the same chain and 2.858 → 0.0153 s for an
8,192-leaf balanced tree. Both exact count digests matched the
repeated-partition oracle in all three alternating runs.
