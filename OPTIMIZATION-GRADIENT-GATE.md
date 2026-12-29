# Optimization success is not an acceptance receipt

[SciPy #27480](https://github.com/scipy/scipy/issues/27480) reports
success with a too-short gradient. We exercised 108 native solves
(two SciPy versions 1.17.0/1.18.1, three solvers, three dimensions,
three gradient cases and two modes). Each version showed six
false successes for short gradients; BFGS rejected all three.
The callback guard rejected all 18 short-gradient calls across versions.

A second control returned a finite, correctly sized gradient with its
last coordinate incorrectly zero. All 36 native/guarded solves
reported success although the result was not the known optimum.
The independent quadratic acceptance check rejected every such
result, including the 12 original shorter-gradient false successes.
All 36 valid-gradient solves passed.

`guarded_gradient(jac)` wraps a single-vector gradient callback and
validates shape and finite real values on each invocation. It does
not prove mathematical correctness. `quadratic_receipt` is a separate
dependency-free acceptance check for the specific known objective
f(x)=sum(x_i**2), never a general optimizer certificate. It compares
the independently calculated value with the solver's declared value
and known optimum. Constraints and other objectives need their own
independently approved acceptance criteria.

```sh
python -m pip install numpy==2.3.5 scipy==1.18.1
python -B -m unittest test_optimization_gradient_gate
python -B optimization_gradient_replay.py --full
```
