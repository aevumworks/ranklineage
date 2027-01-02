# A dependency-free, traceable ring-distance sampler

For a simple undirected graph with an explicit circular node order, this
sampler constructs a new random proposal from the **current** edge
roster, rather than replaying proposals from an unrelated stale trajectory.
It accepts only degree-preserving, nonlengthening swaps. By default it also
requires connectivity at every accepted state and rolls back tentative
disconnecting swaps.

Run on the existing invented [source graph](examples/lattice-trace-demo/plan.json)
with Python only:

```sh
python -S -B lattice_sampler.py examples/lattice-trace-demo/plan.json --plan-sha256 df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af --attempts 400 --seed 1
```

The [actual example](examples/lattice-trace-demo/sampler-observed.json)
accepts 14 of 400 proposed swaps and moves total circular distance from
162 to 156. Every accepted swap preserves degrees and is nonlengthening.
The original graph is unchanged. Other attempt rejections are separately
reported, rather than retrying until an arbitrary number of swaps succeeds.

To pass the selected trace to the independent verifier:

```sh
python -S -B lattice_sampler.py examples/lattice-trace-demo/plan.json --plan-sha256 df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af --attempts 400 --seed 1 --trace-only > selected.json
python -S -B lattice_trace_receipt.py examples/lattice-trace-demo/plan.json selected.json --plan-sha256 df77463205a696f2dd55f08f1a77db6680fb84319647c98b4d9f0ae6045bb8af
```

This is an original sampler: choose two distinct edge slots uniformly,
choose one of the two alternative pairings, reject existing edges and
increasing circular distance, otherwise update the exact current graph.
It uses no dense distance matrix; endpoint distance is calculated from
ring positions. Connectivity is opt-out (`--allow-disconnected`).
The sparse roster, RNG seed and explicit attempt budget are reproducible;
it is not a uniform draw over degree-constrained graphs, a proof of global
optimality or convergence, or a replacement for NetworkX's reference sampling
distribution or published omega. No network library is needed to sample.
Inputs follow the existing 4–512 node graph profile and bounded trace size;
maximum 100,000 attempts, an unsigned 64-bit seed, explicit ring order.

## Independent native acceptance

Each of NetworkX 3.6.1 and 3.7 checked 24 actual synthetic ring trajectories
(12 graphs × two connectivity modes) and two six-node bridge controls.
Across the two runtimes: 52 runs, 19,400 proposals, 1,612 accepted swaps.
Every accepted state was independently reconstructed in NetworkX and
degree-checked; all independent ring trace receipts accepted. In each
bridge control, the connectivity policy rejected two otherwise admissible
disconnecting proposals; allowing disconnection produced two disconnected
accepted states. Native graph library use is for acceptance only.

[3.6.1 results](lattice-sampler-361-observed.json) ·
[3.7 results](lattice-sampler-370-observed.json)

```sh
python -S -B -m unittest test_lattice_sampler -v
python -B lattice_sampler_native.py
```
