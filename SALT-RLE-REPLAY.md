# Validate mask encoding before scoring

The [previous actual scorer replay](SALT-MASK-REPLAY.md) independently
validated the existing MLE-Bench #184 candidate fix. This separate study
checks the **shared RLE decoder** before the scorer. It executes the actual
pinned `grade`, `iou_metric` and `rle_decode` function ASTs with real
pandas DataFrames (2.2.3) and NumPy 2.3.5. The original source files are
hash checked; unrelated imports and the full application are not executed.
All submissions are invented one-row fixtures.

The decoder accepts malformed structures when the odd number of tokens
broadcasts or silently drops a token, or NumPy slices truncate a range
outside the 101×101 raster. Both original and existing scorer candidate
give these six structurally invalid submissions full credit in our controls:

| Input condition | Actual original/candidate | Independent guard |
| --- | --- | --- |
| Odd token count (two forms) | 1.0 / 1.0 | reject |
| Start beyond raster | 1.0 / 1.0 | reject |
| Last-pixel run crosses end | 1.0 / 1.0 | reject |
| Very large start | 1.0 / 1.0 | reject |
| Oversized length | 1.0 / 1.0 | reject |

Two additional **explicit ASCII-decimal policy** controls (signed and
underscore-formatted integers) are accepted by Python's integer parser;
they are not asserted to be structural decoder bugs. The guard refuses
those as well. Four other structural negatives (unsorted, overlapping,
zero length and negative start) already fail in the original/candidate.
Six valid controls retain the existing candidate score, including empty
and adjacent runs and the repaired empty-prediction case.

The independent `strict_binary_rle.intervals` function uses only the
standard library, validating complete positive decimal pairs, sorted
nonoverlapping ranges and exact end bounds before allocating any raster.
It returns half-open zero-based intervals in the declared column-major
linear order; it deliberately sets text and pixel budgets. A rectangular
2×3 placement control also checks the native decoder's orientation.
This is a validation layer, not a production patch to the shared helper
or evidence of natural benchmark prevalence.

## Replay

With NumPy 2.3.5 and pandas 2.2.3, download the two pinned grade.py sources
as in [SALT-MASK-REPLAY.md](SALT-MASK-REPLAY.md), and
[the exact shared utils.py](https://raw.githubusercontent.com/openai/mle-bench/3f3a50b15ed3a7362562dd3153bae373dde8f4d5/mlebench/competitions/utils.py?raw=1)
as `salt-utils.py` (SHA-256
`70f903a5f4eb3bd4500f402cd9817ae06b858c9ca332c607cdd735bfcb09e60a`).

```sh
python -B salt_rle_replay.py salt-base.py salt-pr184.py salt-utils.py
python -S -B -m unittest test_strict_binary_rle -v
```

The frozen [observations](salt-rle-observed.json) record all 18 outcomes.
No external dataset, model, leaderboard run or upstream change.
