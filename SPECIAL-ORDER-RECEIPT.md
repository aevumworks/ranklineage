# Keep missing scores separate from real infinities

[pandas #73334](https://github.com/pandas-dev/pandas/issues/73334) describes
a multi-key sorting regression when missing scores are sorted first.
On actual pandas 2.2.3, all 3,000 synthetic sorts matched an independent
literal reference. On 3.1.2, 204 of 3,000 did not. All mismatches are
in the null-first cases. Both versions match the reference in all 3,000
trials when each key has a separate missing-value mask before its
numeric value (and the original ordinal is an explicit last tie key).

This is a bounded comparison with small float64 values and infinities,
not a claim about every pandas dtype or its full sorting implementation.
For exact ranking, explicitly declare finite signed/unsigned 64-bit
integer keys, null, or the literal strings "-inf" and "+inf".
Each key has asc/desc and first/last null placement. Missing values
are a separate category regardless of direction; global source order
breaks complete ties. Fixed quota is min(k, source size).

```python
from special_order_receipt import select
plan = {"order":["asc","desc"],"nulls":["first","last"],"k":2,
        "rows":[{"id":"a","scores":["-inf",4]},
                {"id":"b","scores":[None,1]},
                {"id":"c","scores":[None,2]}]}
assert select(plan)==["c","b"]
```

Compare a captured list of ordered candidate IDs with the independently
pinned approved plan:

```sh
python -S -B special_order_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

0 = exact order/membership, 1 = different, 2 = unavailable/unsupported.
The report contains mismatch positions and counts, not source values.
Float JSON values and nonstandard infinity/NaN JSON tokens are refused.
No files written, no model calls, no automatic interpretation of absence.
This policy is not an implementation of pandas keep=all or general
arbitrary decimal sorting.

Replay: `python pandas_special_order_replay.py` with pandas 2.2.3 or 3.1.2
and NumPy 2.3.5. Captures include counts per sign/null policy and first six
synthetic discrepancies.
