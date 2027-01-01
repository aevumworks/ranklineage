# Verify integer partition overlap without enumerating ranges

Finite integer progressions are useful for sampled row/record allocation.
A disjointness predicate can disagree with the actual intersection;
[SymPy #32183](https://github.com/sympy/sympy/issues/32183) includes this
ordinary numeric Range case. For exact finite integer inputs, interval
bounds and residue congruences are sufficient: use gcd for compatibility,
then the modular inverse for a common residue and lcm for spacing. The
first overlapping element, last, count and spacing describe the entire
intersection without materializing any members.

```sh
python -S -B progression_overlap_receipt.py examples/progression-overlap/plan.json --plan-sha256 0e4709a065de781012f5be95e58203dd41e5e9074a63d3c79e0951eb55d88268
python -S -B progression_overlap_receipt.py examples/progression-overlap/plan.json examples/progression-overlap/native.json --plan-sha256 0e4709a065de781012f5be95e58203dd41e5e9074a63d3c79e0951eb55d88268
```

The first emits an exact overlap descriptor. The second exits 1 because
the observed predicate says not disjoint while the actual intersection
is empty. Use `correct.json` for exit 0. Invalid evidence exits 2.
Both inputs are read-only. Supports finite signed integer progressions
with nonzero steps, 1024-bit source descriptors, no symbolic or infinite
sets. Result identity is in ascending order; a singleton or empty result
has no observable step. This is not a general symbolic set engine.

Two SymPy releases, 1.13.3 and 1.14.0, each processed 219 invented
finite pairs (438 paired predicate/intersection observations in total).
Six disjointness predicates per version were incorrect; all observed
intersection descriptors were correct for these pairs. The independent
control compared all 219 expected intersections with explicit tiny
Python sets. Tests also exhaustively compare 38,416 small ordered pairs
and an exact 10^100-size nonenumerated progression overlap.

```sh
python -S -B -m unittest test_progression_overlap_receipt
python -B progression_overlap_native.py
```

[1.13.3](progression-overlap-1133-observed.json),
[1.14.0](progression-overlap-1140-observed.json).

## Review a real shard roster

`progression_partition.audit` checks up to 256 explicit named finite
integer shards. It sweeps ascending interval endpoints and performs the
exact congruence check on potentially overlapping pairs. It reports the
first duplicate witness, overlap cardinality and endpoints for each pair.
If any pairs overlap, `unique_members` is deliberately unavailable rather
than assuming pairwise counts can be subtracted from the assignment total.
It does not certify coverage of a required external universe.

```python
from progression_partition import audit
n = 10**100
r = audit([{'id': str(i), 'range': [i, n, 8]} for i in range(8)])
assert r['disjoint'] and r['unique_members'] == n
```

For a JSON list of the same objects, use `python -S -B progression_partition.py
roster.json --roster-sha256 APPROVED_SHA256`. It returns 0 if disjoint, 1 if
any overlap, 2 if unavailable. Tests check huge disjoint/intersecting shards
and small pairwise exact-set controls without enumerating huge inputs.
