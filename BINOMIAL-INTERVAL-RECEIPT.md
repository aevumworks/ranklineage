# Exact one-sided binomial interval receipt

A confidence interval can have perfectly plausible numeric bounds but support the wrong alternative. This independent, dependency-free receipt audits one-sided Clopper–Pearson (beta) intervals for invented binomial counts, with the **approved direction** independently pinned in a plan. For `larger` it requires an upper endpoint of 1, and for `smaller` a lower endpoint of 0.

The moving endpoint is enclosed by exact integer evaluation of the corresponding binomial tail on a dyadic grid (2^-50); an endpoint tolerance of 2e-12 is allowed for floating-point implementations. Counts must be integers and sample size must be 1–200. This does not apply to Wilson, normal, approximate, two-sided, weighted or dependent observations.

```sh
python -S binomial_interval_receipt.py examples/binomial-interval/plan.json examples/binomial-interval/control.json --plan-sha256 19719555e928e2ef31a291bf7bbe8ba3791d154d5c9eaa8a221b059bc0d556a2
```

The native example returns exit 1; the control returns 0. Replacing the plan is not a remedy: keep its SHA separately. The examples are actual outputs from statsmodels 0.15.0 with invented counts; in 88 one-sided beta calls none passed, while all 88 controls using the appropriate endpoint of the two-sided beta interval at double alpha passed independently. See [upstream report #12768](https://github.com/statsmodels/statsmodels/issues/12768). This is an acceptance tool, not an upstream patch or a claim about other methods or versions.

To reproduce the larger batch, install statsmodels 0.15.0 and run `python binomial_interval_native.py /tmp/binomial-capture.json`. It prints accepted and total counts for the native and control groups.
