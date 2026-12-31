# Detect business-day rolling-window boundary loss

[pandas #73387](https://github.com/pandas-dev/pandas/issues/73387) reports
left-endpoint exclusion when traversing a decreasing date index. The independent
receipt checks each output against an approved ordered source roster, using
weekday arithmetic, binary searches on signed ordinals, and exact integer prefix
sums. It needs only the Python standard library.

The scope is deliberately narrow: strictly monotone distinct ISO dates,
Monday–Friday without holidays, positive business-day offsets, integer inputs,
and sums with an empty window worth zero. The endpoint names follow traversal
order. No intraday times, time zones, custom holiday calendar, duplicate dates,
missing values, or fractional arithmetic are admitted. This is an output
acceptance tool, not a general replacement for pandas rolling windows.

Run the independent controls:
```sh
python -S -B -m unittest test_business_window_receipt -v
```
For actual pandas outputs (requires pandas):
```sh
python -B business_window_replay.py
```

On each of pandas 2.2.3 and 3.1.2, 192 native calls over 1,152 synthetic output rows returned 122
incorrect sums in 32 calls, all in decreasing traversal with closed=left or
both. The other six direction/closure groups were exact. Each value is a
small distinct power of two, making lost membership observable. The independent
brute-membership test checks all 192 plans against the binary-search receipt,
plus hand-computed weekday/weekend and large exact integer controls.

To check your own result, create an independently approved plan JSON:
```json
{"direction":"desc","business_days":1,"closed":"both","rows":[{"id":"a","date":"2020-01-08","value":1},{"id":"b","date":"2020-01-07","value":2},{"id":"c","date":"2020-01-06","value":3}]}
```
Observed JSON is an array of ID/sum objects, for example
`[{"id":"a","sum":1},{"id":"b","sum":3},{"id":"c","sum":5}]`.
Supply the SHA-256 of the independently approved plan.
```sh
python -S -B business_window_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```
Exit 0 = exact match, 1 = missing/extra IDs or incorrect sum, 2 = invalid or
unavailable evidence. Output order may differ because results are joined by
unique row identity. No validation of an inferred or mutated plan is implied.
