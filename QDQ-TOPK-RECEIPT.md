# Correct quantization can change which result wins

ONNX [QuantizeLinear](https://onnx.ai/onnx/operators/onnx__QuantizeLinear.html)
rounds to nearest even, and [TopK](https://onnx.ai/onnx/operators/onnx__TopK.html)
breaks equal scores using the lower input-axis index. A correct execution
can therefore change selected items without any operator defect.

For four original scores `[2, 4, 6, 10]/16`, scale 1/4 and zero point 0,
the integer codes are `[0, 1, 2, 2]`. Float Top-1 selects D; after QDQ,
Top-1 selects C. Their original gap was exactly one quantization step,
not smaller than that step. Top-2 has the same membership but reverses order.
With `[2,4,6,11]/16` the strictly greater cutoff gap preserves Top-1.

## Actual native replay

ONNX 1.24.0 ReferenceEvaluator and ONNX Runtime 1.31.1 CPU, NumPy 2.3.5,
opset 19, run the same checker-valid, fictional graph with no weights.
The graph returns actual quantized codes and dequantized values, plus
sorted TopK values/indices for both float and QDQ branches. Code, score
and index binding are compared independently. Each engine evaluates
6,561 ordered four-score vectors (all entries 2/16 to 10/16) at k=1,2,3,
for 19,683 decisions per engine:

| Result | ReferenceEvaluator | CPU Runtime |
|---|---:|---:|
| Conformance failures | 0 | 0 |
| Membership changes | 5,887 | 5,887 |
| Order-only changes | 4,112 | 4,112 |
| Membership changes at exactly one step | 171 | 171 |
| Strictly larger cutoff gap, membership unchanged | 1,220/1,220 | 1,220/1,220 |

These intentionally boundary-heavy cases are not model accuracy rates.
They do not diagnose an operator bug. A strict cutoff gap greater than
one common unsaturated quantization step protects membership against
this specific tie mechanism, not order inside the selected set.

```sh
python -m pip install onnx==1.24.0 onnxruntime==1.31.1 numpy==2.3.5
python qdq_topk_replay.py
```

Recorded output: [qdq-topk-observed.json](qdq-topk-observed.json).

## Check a declared ranking decision

The read-only dependency-free receipt takes an independently approved
JSON plan (explicit integer grid, common step in grid units, stable IDs
in actual axis order, k) and independently collected observed codes and
ordered IDs. For example, plan.json:

```json
{"step_units":4,"cases":[{"scores":[2,4,6,10],"ids":["A","B","C","D"],"k":1}]}
```

observed.json:

```json
[{"codes":[0,1,2,2],"float_ids":["D"],"qdq_ids":["C"]}]
```

```sh
python -S -B qdq_topk_receipt.py plan.json observed.json \
  --require-plan-sha256 <independently-approved-plan-digest> \
  --require-preservation membership
```

Default `none` checks representation-specific conformance. Choose
`membership` or `order` only if the consumer explicitly requires that
property relative to the original scores. Drift counts describe the
independent plan oracle, not the actual delivery when conformance fails.
Exit 0 = selected acceptance policy met, 1 = mismatched result or unmet
policy, 2 = unsupported/invalid evidence. No files are changed.

The scope is nonnegative exact score-grid integers, common positive scale,
zero point 0, uint8 without clipping, descending TopK with sorted results
and lower-index tie priority. It does not infer arbitrary floating-point
rounding, per-axis scales, signed types, calibration, model quality or
whether the observed data really came from a declared runtime.

```sh
python -S -B -m unittest test_qdq_topk_receipt -v
```

## No-install quick trial

Extract the source ZIP and run this from its root with Python 3.10+:

```sh
python -S -B try_qdq_topk.py
```

Twelve real CLI invocations over four literal, fictional controls compare
conformance only, required membership and required order. The exactly
one-step tie changes Top-1 membership; the Top-2 tie only reorders;
a strictly larger gap preserves all selections in its control; the
deliberately incorrect engine observation fails conformance. Six
verdicts pass and six reject. No third-party packages, inference, input
file selection or network needed. The temporary fixture files are
read-only during review, then cleaned by the trial.

[Recorded trial](qdq-topk-trial-observed.json). This quick trial is not an
ONNX engine execution; the separate native replay above is.
