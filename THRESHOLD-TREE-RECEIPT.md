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
