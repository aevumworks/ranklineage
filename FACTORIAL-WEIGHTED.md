# Exact sensitivity with explicitly unequal independent factor priors

The [uniform complete-factorial tool](FACTORIAL-SENSITIVITY.md) assumes
every level of each factor is equally probable. That can be unsuitable
when evaluating deployment settings under an approved nonuniform mixture.
This extension accepts positive integer weights in declared level order,
representing exact relative probabilities for each axis. Weights are
not inferred from the observed roster. Every combination is still required;
dependent factors, zero weights, sparse designs, continuous distributions
and constant outcomes are deliberately outside the contract.

Using a product of independent level weights, integer centered outcomes,
and exact rational conditional moments avoids expansion of replicated
observations. Rescaling all weights on one axis has no effect. With
additive binary factors and unequal weights (1:3, 2:1), first and total
indices equal 27/155 and 128/155 rather than the uniform 1/5 and 4/5.

Five synthetic weighted grids with 4–24 outcomes were checked against
an independently replicated weighted multiset and direct conditional
means. Both SciPy 1.17.0 and 1.18.1 (NumPy 2.3.5) ran 20 native
`sobol_indices` comparisons per version using explicit discrete
probability distributions, two seeds and 256/2048 samples. Exact results
agreed with the replicated oracle; the largest native absolute error at
2048 was 0.01274203 per version. These are numerical controls, not
expensive simulator runs or a claim that this is a new sensitivity theory.

Use an independently approved 12-row sample without NumPy/SciPy:

```sh
python -S -m factorial_weighted factorial-weighted-demo/approved.json --sha256 APPROVED_SHA
python -S -m unittest test_factorial_weighted test_factorial_sensitivity
```

[Approved input](factorial-weighted-demo/approved.json) and
[exact result](factorial-weighted-demo/result.json). APPROVED_SHA for
this demo is listed below. For native research, install the pinned
SciPy/NumPy versions and run `factorial_weighted_native.py`.

Demo plan SHA-256: `2ff19f28a61c02525245b1cf9da56c20e49c123d7a03e2571676dfc60e0dad09`.

A separate exact stress control uses all 4096 outcomes of twelve binary
factors, each with weights 999999:1. Replication would imply a total
integer mass of 10^72; the integer grouping operates on the 4096 actual
rows and returns first/total 1/12 for every additive factor. This is a
mathematical stress case rather than a large Monte Carlo run.
