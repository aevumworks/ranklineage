# Rolling variance: verify the divisor, not just the output shape

A local synthetic study motivated by [xarray #12228](https://github.com/pydata/xarray/issues/12228)
uses xarray 2026.12.0, Bottleneck 1.6.1, NumPy 2.3.5, and pandas 3.1.2.
Four integer-or-missing series, three trailing window sizes, two minimum
observation counts, three ddof values and acceleration on/off give
144 actual variance calls. All 72 unaccelerated calls agree with an
independent exact rational reference. All 24 accelerated ddof=0 controls
agree too; 19/24 ddof=1 and 20/24 ddof=2 accelerated calls disagree.
The test is for trailing integer-input variance, not std, Dask, arbitrary
floating-point data or all versions.

The receipt computes exact sum, squared sum and finite count in a rolling
window. It compares numeric values using the fixed tolerance
max(1e-12, abs(expected)*1e-12); missing expected values require null.

Plan JSON: {"values":[1,2,3],"window":3,"min_periods":3,"ddof":1}.
Observed JSON: [null,null,1.0].

```sh
python -S -B rolling_variance_receipt.py plan.json observed.json --require-plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_rolling_variance_receipt
# Optional native replay after installing exact dependencies in an isolated environment
python -B rolling_variance_replay.py
```

Exit 0 match, 1 differences, 2 unavailable. No real datasets or service
requests are used. The replay emits all actual observations and verdicts;
the checked-in summary records backend-specific mismatch counts.
