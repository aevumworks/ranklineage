# Live early stopping needs graded evidence

[RSIGame's live monitor at aa60eec5](https://github.com/WenyiWU0111/RSIGame/blob/aa60eec5e9a80ee15be287635811351afdba7277/src/rsigame/monitor/live.py)
documents that ungradable checkpoints cannot earn a stop. Its underlying
champion-only trace rule, however, does not distinguish an actual kept
comparison from an unchanged champion following a failure.

The replay imports the two exact upstream files (hashes pinned in the
script), constructs the real `LiveMonitor`, calls its real
`consider` and `stop` methods, and verifies the JSONL records it writes.
Only the game/judge decision boundary is replaced by a fictional stub.
No game, provider API, model, or scored paper trace is used. This is
a live-mode calibration, not a claim about reported paper results.

| Fictional checkpoints, K=3 | Native first stop | Reset on failure | Pause on failure |
| --- | ---: | ---: | ---: |
| First, no recording ×3 | 12 | none | none |
| First, judge failure ×3 | 12 | none | none |
| First, null-delta keep ×3 | 12 | none | none |
| First, graded keep ×3 | 12 | 12 | 12 |
| First, keep, no recording, keep ×3 | 12 | 18 | 15 |

For each of K=1,2,3, 256 synthetic four-event sequences follow the first
checkpoint. The native stop disagrees with each explicit policy in 492
of 768 constructed controls. The two alternative policies themselves
disagree in 22 controls. These ratios characterize a deliberately
enumerated fixture family, not production frequency. Because live
execution would actually stop early, the replay continues the hypothetical
trace to measure the two counterfactual policies.

## Use the receipt

Independently retain the policy bytes, e.g.
`{"k":3,"ungraded_policy":"reset"}` (or explicitly choose `pause`).
The evidence JSON must contain an ordered `trace` list of the declared
RSIGame-style checkpoint rows and `claimed_stop` as null or
`{"round":12,"champion":3}`. Do not derive the actual policy from
the trace. A declared `kept` record only earns comparison credit when
its owner matches the held champion and its delta is finite and numeric;
a null delta is ungraded. An ungraded event may not change the champion.
Malformed, unknown or out-of-order events are unavailable.
The receipt recomputes the first eligible stop, compares it with the
claim, and reports the policy identity and evidence counts.

```sh
python -S -B live_stop_receipt.py policy.json evidence.json --require-policy-sha256 PIN
python -S -B rsigame_live_stop_replay.py /path/to/pinned/rsigame/src/rsigame/monitor
```

Exit 0 means consistent with the explicitly declared policy; 1 means
a different first eligible stop; 2 means unavailable. A trace may still
lie about whether a comparison truly occurred. The receipt verifies
declared evidence, not judgment authenticity, model performance, or
the correctness of either stopping policy. Historic offline arithmetic
is intentionally not altered. [Observed calibration](rsigame-live-stop-observed.json).
