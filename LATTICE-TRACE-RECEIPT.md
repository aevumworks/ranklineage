# Ring-lattice reference swap monotonicity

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
