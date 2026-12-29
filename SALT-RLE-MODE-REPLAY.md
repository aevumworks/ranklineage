# Validation must be invariant to interpreter optimization

The shared RLE validation reported in [MLE-Bench #185](https://github.com/openai/mle-bench/issues/185)
also has an execution-mode boundary: Python's optimized bytecode omits
`assert` statements. Comparing only normal execution misses that
difference. The original and a separately reviewed explicit-error
candidate are compared using the real pinned upstream decoder and
grader function ASTs, compiled with `optimize=0` and `optimize=1`.
NumPy 2.3.5 and pandas 2.2.3; only tiny fabricated masks and submissions,
no datasets, real leaderboard evaluation or model calls.

The candidate mechanically converts decoder assertions to explicit
exceptions and inserts complete-pair and Python-integer end checks.
It preserves the grader's existing `AssertionError` wrapping, valid
column-major layout and intentional empty masks. No change to scoring
or the meaning of a valid mask is proposed here.

| Decoder / grade validation | Normal: approved outcomes | Optimized: approved outcomes | Cases with mode divergence |
| --- | ---: | ---: | ---: |
| Original | 17/25 | 6/25 | 11 |
| Explicit guard candidate | 25/25 | 25/25 | 0 |

The 25 independently specified cases include 12 malformed RLE controls,
three invalid argument types, six valid empty/boundary/column-major mask
controls, and four malformed TGS-grade input controls. Expected valid mask
digests are independently constructed from explicitly authored offsets,
not from the decoder. An identical wrong result under both modes is still
wrong: the separate receipt checks approved outcomes as well as mode
invariance. Accepted outputs are represented by digests, not scores.

The historical upstream v1 README explicitly defers grading fixes to
the batched v2 effort. This is an offline reproducibility experiment,
not a v1 patch, benchmark submission or leaderboard change.

## Run

Download the exact pinned sources described in
[SALT-RLE-REPLAY.md](SALT-RLE-REPLAY.md) as `salt-utils.py` and
`salt-base.py`. The program validates their published byte hashes before
executing only the selected functions.

```sh
python -B salt_rle_mode_replay.py salt-utils.py salt-base.py
python -S -B -m unittest test_execution_mode_receipt -v
```

The recorded [observation bundle](salt-rle-mode-observed.json) contains
the explicit fixture contract, both mode rosters and both independent
verdicts. The second command verifies all recorded cases without NumPy or
pandas. Use the generic receipt for an independently approved fixture
contract with version 1, case IDs and exact outcome declarations
(`{"accepted":false,"exception":"AssertionError"}` or
`{"accepted":true,"result_sha256":"..."}`). Supply an observation
array with one `{"case":"...","mode":"normal","outcome":{...}}`
and one `"optimized"` record per case, and retain the independently
approved contract's byte SHA-256:

```sh
python -S -B execution_mode_receipt.py approved.json observed.json \
  --require-contract-sha256 APPROVED_CONTRACT_SHA256
```

Exit 0 matching approved outcomes in both modes, 1 differs, 2 unavailable
or malformed evidence. No data or code is executed by the receipt, no
automatic retries, and it cannot attest provenance or prove that a real
benchmark used the modes claimed in supplied observations.
