# Statistical evidence acceptance: a three-study offline quickstart

Download the [source ZIP](https://github.com/aevumworks/ranklineage/archive/refs/heads/main.zip),
extract it and run from the extracted folder with Python 3.10+:

```sh
python -S -B try_statistical_receipts.py
```

This single command exercises the actual receipt CLIs on captured
native results from three independently reproduced studies, without
importing Arrow or SciPy. Expected: six correct observations accepted,
eight erroneous observations rejected, and three stale approvals refused.
A successful trial means the expected decisions match; it does not mean
the underlying failed native computations passed.

| Choose the check for your own data | What it detects |
|---|---|
| [Aggregate / minimum count](GROUP-MIN-COUNT-RECEIPT.md) | Null and group count errors |
| [Integer kurtosis](EXACT-KURTOSIS-RECEIPT.md) | Chunked vs contiguous result drift |
| [Binary64 standardized moments](SCALE-MOMENTS-RECEIPT.md) | Overflow/underflow, false zero or NaN |
| [Weighted inverse CDF](WEIGHTED-QUANTILE-RECEIPT.md) | Zero-weight and infinity mishandling |

The combined trial verifies the committed capture byte digests and
expected individual reports before and after running. It does not
download or execute external software or change the input files.

## Aggregate-only trial and optional large CSV


Download the [source ZIP](https://github.com/aevumworks/ranklineage/archive/refs/heads/main.zip),
extract it, and run from the extracted folder with Python 3.10+:

```sh
python -S -B try_statistical_evidence.py
```

Five actual captured native observations: grouped min_count failure,
native scalar control, contiguous kurtosis, chunked kurtosis failure,
and interleaved control. The demo pins the capture/report bytes, creates
temporary plan and result files only, and calls the real independent
receipt CLIs. Expected verdicts are reject/pass/pass/reject/pass; the
trial itself exits 0 only when these verdicts and read-only boundaries
match. It does not run Arrow or infer performance.

For a real 2,097,152-row synthetic CSV (about 24 MB), additionally run

```sh
python -S -B try_statistical_evidence.py --large-csv
```

The optional command creates the same fictional CSV entirely in a
disposable temporary directory, verifies its source digest, runs three
more actual CLI checks against captured native observations, verifies
the original CSV is unchanged, and cleans up its own temporary files.
The additional verdicts are pass/reject/reject. These native result
strings were previously captured from PyArrow 27.0.0, rounded for the
report; actual replay checks against full observed decimal strings.
Both 25.0.1 and 27.0.0 produced the same displayed results.

To use the tools on your own independently approved inputs see
[minimum-count receipt](GROUP-MIN-COUNT-RECEIPT.md) and
[exact peak-shape receipt](EXACT-KURTOSIS-RECEIPT.md).

For grouped permutation tests, [Group-preserving permutation receipt](GROUPED-PERMUTATION-RECEIPT.md)
checks recorded label vectors independently of the score and p-value.
