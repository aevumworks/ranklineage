# Exact same-day offset-clock median absolute deviation

[DuckDB #31192](https://github.com/duckdb/duckdb/issues/31192)
reports inaccurate median absolute deviations for `TIMETZ`.
Offset-aware clock labels are not elapsed durations; the chosen
reference-day convention must be explicit before statistics.

This local experiment uses six invented clock sequences, five
offset patterns and present/missing variants: 60 native queries
each in DuckDB 1.5.6 and 2.0.1. Both versions returned an
incorrect direct `mad(TIMETZ)` in 54 of 60 cases. A separate
integer UTC-microsecond projection followed by `mad` matched an
independent Python Fraction median in all 120 comparisons.
The projected values are bounded within one reference day, so all
quarter-microsecond outputs are exactly representable in binary64.
No full timezone, circular-time or calendar interpretation is implied.

The standalone read-only CLI operates on original CSV clock labels;
it returns exact median/MAD in microseconds as rational strings.
It accepts a blank field as missing, requires an explicit offset and
rejects UTC day crossing, invalid values and all-missing input.
It does not infer offsets, wrap times across midnight, or treat
time-only values as dated timestamps. For a real cross-midnight shift,
supply dates to a separate elapsed-time analysis instead.

```sh
python -S -B time_mad_receipt.py examples/time-mad.csv
# {"count": 3, "missing": 0, "median_us": "32400000000", "mad_us": "3600000000"}
python -S -B -m unittest test_time_mad_receipt
```

[DuckDB 1.5.6 captures](time-mad-156-observed.json) ·
[DuckDB 2.0.1 captures](time-mad-201-observed.json).
Replay with exact DuckDB version installed using
`python -B time_mad_native.py`. Native observations are offline only.
