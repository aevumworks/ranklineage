# What changes when the lattice swap objective is corrected?

The independent [ring-lattice trace receipt](LATTICE-TRACE-RECEIPT.md)
found accepted swaps that increase the intended distance objective.
Rejecting stale proposals from a previously recorded trajectory does
not simulate a corrected stochastic algorithm. This experiment instead
runs the exact installed NetworkX function with only the predicate
proposed in [NetworkX #9212](https://github.com/networkx/networkx/issues/9212)
changed in a local, source-pinned copy. It does not alter the installed
package or claim an upstream fix.

The unchanged local clone is verified against the actual public native
function before comparison. Only the tested simple undirected graph
profile is supported; the experimental clone explicitly prepares the
random state and bypasses public decorators. Exact source hashes guard
both the lattice and omega function copies. No arbitrary input code
is accepted.

## Paired native experiments

On each installed NetworkX 3.6.1 and 3.7, twelve synthetic ring graphs use
the same node order, distance matrix, initial graph, seed, and iteration
budget. Connectivity is disabled for the **trace** experiment so the
captured four-event groups are accepted swaps, not tentative rollback
events. The independent receipt verifies graph identity, preserved degrees
and each objective delta.

| Per runtime | Accepted swaps | Lengthening swaps |
|---|---:|---:|
| Unmodified native | 1,563 | 163 |
| Counterfactual predicate | 1,241 | 0 |

All 2,482 corrected accepted swaps across both runtimes were nonlengthening.
The stochastic path changes after the first rejected proposal; the
different accepted swap count is not a speed benchmark.

The same source-pinned change was then evaluated through a local copy of
the actual omega implementation, with its usual connectivity behavior
and independent initial seeds. The native omega copy exactly agreed with
the public function before applying the lattice change. Both tested
library versions produced these four pairs on 20-node synthetic graphs
(niter=2, nrand=3):

| Rewiring probability | Seed | Native omega | Corrected counterfactual |
|---|---:|---:|---:|
| 0.2 | 2 | 0.163304 | 0.202034 |
| 0.4 | 2 | -0.013492 | 0.356939 |
| 0.2 | 7 | 0.514873 | 0.513806 |
| 0.4 | 7 | 0.470286 | 0.561293 |

One pair crosses zero; this illustrates why the predicate can influence
a downstream scientific measure, not a claim about real networks or a
general accuracy improvement. Four deterministic pairs are not population
estimates or statistical significance. The omega runs are distinct from
the no-connectivity trace runs.

[3.6.1 exact capture](lattice-counterfactual-361-observed.json) ·
[3.7 exact capture](lattice-counterfactual-370-observed.json)

```sh
python -B lattice_counterfactual_native.py
```

Requires one of the reviewed installed NetworkX versions and NumPy.
The source is read locally; no service or actual network data is used.
