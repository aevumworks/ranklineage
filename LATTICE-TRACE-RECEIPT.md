# Ring-lattice reference swap monotonicity

[Current-state ring sampler](LATTICE-SAMPLER.md): generate new nonlengthening swaps with an optional disconnection rejection policy; no NetworkX needed.

[Source-pinned one-predicate counterfactual and actual omega effects](LATTICE-OMEGA-COUNTERFACTUAL.md) extend this trace study without claiming a general upstream fix.

Rewiring a simple graph can preserve every node degree while increasing
the intended lattice distance, even when the algorithm is intended to
move ties closer to the diagonal. The effect matters for graph simulation
and small-world topology analysis; no claim about a specific real
scientific network or its omega score is made.

Inspired by [NetworkX #9212](https://github.com/networkx/networkx/issues/9212),
we record actual accepted swaps with connectivity disabled and supply an
explicit circular node order and independently calculated distance matrix.
Across twelve synthetic graphs per NetworkX 3.6.1 and 3.7, each build
accepts 1,563 swaps; 163 increase the intended ring-distance objective,
by 930 aggregate distance units. Both final edge sets and degree
rosters match the independent replay (3,126 swaps, 326 lengthening in
the two builds). A smaller final total is not proof that every
individual accepted swap met its monotonicity requirement.

The offline receipt checks the actual added and removed undirected edges,
four distinct vertices and preserved endpoint degrees, exact final graph
identity and the signed circular-distance change for every swap.
It does not generate graph swaps, calculate omega, or infer ordering.

```sh
python -S -B -m unittest test_lattice_trace_receipt
python -B lattice_trace_native.py
```

A full synthetic native trace and its independent source graph are
included in `examples/lattice-trace-demo`. The file CLI is read-only,
requires only Python, and reports 0 matched, 1 lengthening or final
graph difference, 2 unavailable. It checks only ordinary simple
undirected edge sets under the declared ring order.

For the actual recorded example, the graph's total ring distance
increases from 162 to 172 and 12 of 54 accepted swaps lengthen ties,
yet its edge and degree identities replay correctly:

```sh
python -S -B lattice_trace_receipt.py examples/lattice-trace-demo/plan.json examples/lattice-trace-demo/native.json --plan-sha256 df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af
```

This deliberately returns exit 1 with the precise swap positions. The
fixture is a small invented graph; no real network data is included.

## Guard an explicit proposal stream

To apply this invariant before accepting a proposed two-edge swap,
the standalone guard reads a pinned initial graph and an explicit
proposal list. It rejects proposals that lengthen the objective, and
separately rejects proposals whose edges no longer match the current
graph after earlier rejections. It returns an accepted trace and the
independent trace receipt without modifying the original inputs.

```sh
python -S -B lattice_proposal_guard.py examples/lattice-trace-demo/plan.json examples/lattice-trace-demo/native.json --plan-sha256 df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af
```

When the native trace is considered merely a proposal stream, 8 of its
54 proposals can be applied; 3 still lengthen the objective and 43 are
stale after earlier proposals are rejected. The selected trajectory
ends at ring distance 158 rather than 172, with the same node degrees.
It is **not** a recreation of what a corrected stochastic NetworkX
algorithm would sample, and it does not promise connectedness or
calculate small-world omega.

Across the two real native trajectory sets (3,126 proposals), the same
guard selects 1,166 legal nonlengthening swaps, rejects 114 lengthening
proposals and 1,846 stale ones. All 24 selected traces independently
pass the exact invariant. The separate native replay command is
`python -B lattice_guard_native.py`; no NetworkX installation is needed
for the guard on an already recorded proposal list.
