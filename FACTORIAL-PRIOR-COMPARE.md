# Which factor matters most under different approved priors?

An exact ranking can still be sensitive to the input probability model.
The same complete factorial outcomes are evaluated under an explicit
roster of independent discrete priors with positive integer weights.
The portable tool reports exact first and total sensitivity fractions
and every factor pair's order across the *enumerated* priors:
strict reversal, tie-sensitive, or invariant within those scenarios.
It is not robust optimization over untested distributions, causal
importance, a sparse-data estimator, or a novel sensitivity measure.

The included eight-outcome synthetic simulation uses three factors and
four independently declared priors. The same outcomes produce four
strict reversals among six metric/factor comparisons. The report never
chooses one prior or re-runs a simulator. An independent expanded
conditional-mean oracle verifies every exact result for this small demo.

Download [factorial-prior.pyz](factorial-prior-demo/factorial-prior.pyz)
and [approved.json](factorial-prior-demo/approved.json). Python 3.10+
and the standard library are sufficient; no installation or API required.

```sh
python -S factorial-prior.pyz approved.json --sha256 APPROVED_SHA
```

[Expected report](factorial-prior-demo/report.json). Actual CLI replay
in a new working directory, wrong-digest refusal and deterministic
rebuilding have been checked. Review the source for the established
[uniform](FACTORIAL-SENSITIVITY.md) and [weighted](FACTORIAL-WEIGHTED.md)
estimator assumptions.

Approved demo SHA-256: `e255f278eb77a0f6dbe272f89e5a8946fb809d2b6f6738bcc1f56d7cb4660ebc`.

Zipapp SHA-256: `6edb617e50372831574860947b586a590779f0d9bbca82010be7a46e81321725`.
