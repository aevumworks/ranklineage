# Try statistical evidence acceptance without installing Arrow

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
