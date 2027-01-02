# Exact sensitivity indices from already evaluated factorials

For a complete independent *uniform discrete* design, first-order
and total Sobol sensitivity indices do not need Monte Carlo sampling.
This is useful when simulation or agent experiment outputs are already
available for every combination. The approved input explicitly lists
each factor's levels, a complete Cartesian roster, and integer outcomes.
Rows may arrive in any order; missing or duplicate rows and constant
outcomes are refused. This is not a method for sparse observational data,
continuous inputs, dependent factors, or unknown probability weights.

For a factor i, S_i = Var(E[Y | X_i]) / Var(Y) and
T_i = 1 - Var(E[Y | X_-i]) / Var(Y). Integer centered sums
compute these ratios exactly with fractions. An independent pairwise
conditional-difference oracle validates the implementation; an additive
design gives 1/5 and 4/5, and a pure interaction gives zero first-order
and one total effects. No external model calls are made by the exact tool.

Two real SciPy releases (1.17.0 and 1.18.1, NumPy 2.3.5) used
`sobol_indices` on five synthetic discrete factorial functions with
4–24 points, two seeds, and sample counts 256/2048: 20 native runs and
105,984 sampled evaluations per release. The exact results agreed with
the independent oracle in all five designs; at 2048, maximum native
absolute deviation was 0.00424088 for both versions. The native function
used a dictionary of authored simulation outcomes, not expensive
simulator calls. This illustrates the sampling difference, not a general
performance benchmark or evidence that arbitrary existing data suffice.

Try an actual 12-row approved example without SciPy:

```sh
python factorial_sensitivity.py factorial-sensitivity-demo/approved.json --sha256 APPROVED_SHA
python -m unittest test_factorial_sensitivity
```

For the demo, APPROVED_SHA is listed below. [Exact result](factorial-sensitivity-demo/result.json).
The optional `factorial_sensitivity_native.py` replays the native study.

Demo plan SHA-256: `ec9d2209e81fb6919b311c7af1f2cb1e439ad9104d3e7f122b88abade2837332`.
