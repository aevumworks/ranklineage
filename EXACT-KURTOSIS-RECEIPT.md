# Exact integral kurtosis across partitions

[Apache Arrow #56411](https://github.com/apache/arrow/issues/56411)
reports a signed-integer overflow in chunked moment merging. We ran
actual PyArrow 25.0.1 and 27.0.0 with NumPy 2.3.5 on six synthetic
integer-valued float64 series (2 million through 4,194,304 values)
in three representations: contiguous, sorted halves, and interleaved
halves. Both versions have five incorrect results out of 18
comparisons each. All contiguous controls match the exact reference;
at 2,097,152, sorted halves return about -2.325 instead of -1.2,
below the population excess kurtosis lower bound -2. At 4,194,304,
both chunked layouts report infinity. Small differences in the
interleaved means can hide the defect prior to that threshold.
This does not imply all workloads at those sizes are affected.

## A dependency-free independent reference

For exact integer data, collect n and four raw power sums S1…S4 as
arbitrary-precision integers. These additive moments can be computed
over independently declared ranges using closed-form sums and merged
without allocating the full range. Define

* M2 = n S2 - S1²
* M4 = n³ S4 - 4 n² S1 S3 + 6 n S1² S2 - 3 S1⁴
* population excess kurtosis = M4 / M2² - 3

The exact rational result is independent of partitioning or order,
and affine translation is handled without numerical cancellation.
Zero variance or an empty series is undefined, not a successful
nonfinite observation. An independent literal Fraction-centered
oracle checks 300 arithmetic range cases and additional explicit
small-value and translated controls, including the exact lower bound.

An independently pinned plan specifies source segments and an
absolute tolerance as a finite decimal string. A segment is one of
{"start":0,"step":1,"count":2097152} or {"values":[1,2,3]}.
Counts are bounded, signed integer endpoints checked, and literal
values limited to 100,000 in total. The observed JSON is
{"count":2097152,"value":"-1.200000000000546"}; undefined is explicit
JSON null, not "nan" or "inf". Values use decimal strings to avoid
conversion via binary floating point.

```sh
python -S -B exact_kurtosis_receipt.py approved.json observed.json \
  --require-approved-sha256 <independently-approved-plan-digest>
```

Exit 0 matched; 1 mismatch (including count or nonfinite value);
2 invalid/unavailable evidence. The checker doesn't validate the
producer's input identity beyond count and this statistic, infer
bias-correction conventions, handle arbitrary fractional data or
missing-value policies, or modify any input. It compares population
Fisher excess kurtosis only. The native replay checks the full
observed decimal representation, then reports values rounded to 12
significant digits for portable evidence.

```sh
python -S -B -m unittest test_exact_kurtosis_receipt -v
python -m pip install numpy==2.3.5 pyarrow==27.0.0
python -B exact_kurtosis_replay.py
```

[25.0.1 report](exact-kurtosis-25-observed.json) ·
[27.0.0 report](exact-kurtosis-27-observed.json)

## Verify an actual large CSV without loading all values

The verifier can also stream one selected signed-integer CSV column.
The approved JSON plan is now

```json
{"source_sha256":"<approved exact CSV SHA-256>","column":"score","null_policy":"reject_empty","absolute_tolerance":"1e-9"}
```

```sh
python -S -B exact_kurtosis_receipt.py approved.json observed.json \
  --require-approved-sha256 <approved-plan-digest> --source-csv readings.csv
```

The source bytes are hashed during the same bounded read that produces
the five exact moments. The digest must match before a receipt is
returned. UTF-8 comma-CSV, a unique nonempty header, strict row width,
and signed int64 decimal tokens are required. Either reject empty
selected cells or explicitly choose "skip_empty"; the observed count
must be the valid integer count, with total and skipped rows reported
separately. Whitespace, fractional text, invalid UTF-8, NUL, BOM and
ambiguous headers are refused; unrelated quoted fields may span lines.
File, record, column and row bounds apply (256 MiB and 10 million data
rows maximum). The verifier accumulates only moments and the current
bounded record, not an array of all values. It reads only and never
changes the CSV; use a quiet source file and independently approved
digest.

Native replay creates a deterministic 2,097,152-row CSV with a periodic
signed measurement and an offset after the midpoint. This is not the
uniform range control: exact streamed moments agree with independent
period-count arithmetic. Both Arrow versions read the same file,
perform contiguous, two-halves and native CSV-chunk calculations,
and compare against the streamed rational reference. On both versions,
the exact value is about -1.978702752. The contiguous calculation
matches, two halves return -3.957371066, and the 23 chunks from the
ordinary CSV reader return -2.041283755. The exact count and all four
raw moments match the independently computed pattern. The 23,897,911
source bytes retain their digest. All inputs are fictional.

```sh
python -B exact_kurtosis_csv_replay.py
```

[25.0.1 CSV report](exact-kurtosis-csv-25-observed.json) ·
[27.0.0 CSV report](exact-kurtosis-csv-27-observed.json)
