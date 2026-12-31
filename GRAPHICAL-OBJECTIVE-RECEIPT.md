# Graphical-lasso objective convention receipt

A numerical objective can be computed correctly under one convention and look wrong under another. For positive-definite empirical covariance `S`, precision `P`, dimension `p`, and nonnegative penalty `alpha`, explicitly distinguish:

- Penalized objective: `trace(S P) - logdet(P) + alpha * sum(abs(P[i,j]), i != j)`.
- Gaussian negative twice log likelihood with penalty: add `p log(2 pi)`.
- Legacy shifted cost: add `2 p log(2 pi)` to the penalized objective.

The standard-library reviewer computes the log determinant by Cholesky factorization, with finite/symmetric/positive-definite checks. It recomputes the stated quantity from the approved covariance and receiver's actual precision, not a claim that the solver converged or found a global optimum.

Example approved plan: `{"empirical":[[1,0],[0,1]],"alpha":0,"convention":"penalized","atol":1e-8}`. Actual output: `{"precision":[[1,0],[0,1]],"cost":2}`. Pin the original plan's SHA-256 before obtaining the observation.

```sh
python -S -B graphical_objective_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_graphical_objective_receipt
```

Exit 0 match, 1 different convention or value, 2 invalid evidence. Narrow scope: well-conditioned positive-definite matrices up to dimension 128, finite binary64 inputs and explicit absolute tolerance. It does not validate arbitrary singular empirical covariance or establish comparability across different feature sets.

## Native experiment

Scikit-learn 1.8.0 and 1.9.1 each ran 288 actual `graphical_lasso` calls across 4 dimensions, 3 scales, 3 correlations, 4 penalties and 2 solver modes. Each of the 576 returned costs matched the legacy shifted convention; none matched the unshifted or single-constant Gaussian convention at 1e-8. Separate NumPy trace/log-determinant computations agreed with the Cholesky oracle. Some solver runs raised convergence warnings; this experiment makes no convergence or precision-matrix correctness claim.

For identity with three dimensions, the penalized value is 3, while the exposed value is about 14.027262398. The shift is constant within fixed dimension, so does not change that dimension's cost ordering; it grows with dimension. Motivation: [scikit-learn #35892](https://github.com/scikit-learn/scikit-learn/issues/35892), which explicitly requests triage before PRs. No upstream changes were made.

```sh
python -m pip install scikit-learn==1.9.1 numpy==2.3.5 scipy==1.17.0
python -B graphical_objective_replay.py
```
