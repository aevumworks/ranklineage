# Least-squares endpoint stationarity

A path solver may report fitted coefficients while not reaching the ordinary
least-squares optimum. For a bounded integer design and target, this receipt
independently checks the normal equations of the declared least-squares
objective using exact rational residual arithmetic. It accepts coefficients
as decimal strings, optional intercept, and explicit tolerance. A pass is
approximate stationarity only: it does not prove unique coefficients,
well-conditioning, ranking quality, or correctness of every path step.

Example: the constant fit of two values 1 and 3 is 2 even when residuals
are nonzero.
```python
from least_squares_endpoint import stationarity
print(stationarity([[1], [1]], [1, 3], ["2"], tolerance="0"))
```

[scikit-learn issue #35913](https://github.com/scikit-learn/scikit-learn/issues/35913)
motivated an independent synthetic experiment. The reporter owns a proposed
upstream fix and awaits triage; this is a separate receipt, not a solver fix.
With 150 generated full-rank 30×8 integer designs each for fits through the
origin and with intercept, scikit-learn 1.8.0 and 1.9.1 each produced four
Lars endpoints that fail the checked stationarity condition. All 600
independent NumPy least-squares controls pass. In these specific cases
the flag agrees with the coefficient comparison; this does not imply
equivalence for poorly conditioned problems or regularized objectives.
No live data or proprietary model is used.

```sh
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B least_squares_endpoint_replay.py
python -S -B -m unittest test_least_squares_endpoint
```
