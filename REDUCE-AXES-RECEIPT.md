# ONNX empty-axis reduction intent

An empty axis list is not necessarily “reduce no axes”. The ONNX
[ReduceMean](https://onnx.ai/onnx/operators/onnx__ReduceMean.html),
[ReduceSum](https://onnx.ai/onnx/operators/onnx__ReduceSum.html) and
[ReduceMax](https://onnx.ai/onnx/operators/onnx__ReduceMax.html)
operators in opset 18 use the `noop_with_empty_axes` flag to
distinguish no-op from reduction over all axes when axes are absent
or empty. A model exporter that changes this declaration can
change output rank, values and downstream interpretation.

## Actual local runtime

ONNX 1.22.0, ONNX Runtime 1.26.0 CPU, NumPy 2.3.5. Two nonempty
eight-element integer-valued float32 shapes (2×4 and 2×2×2),
three operations, absent/empty/explicit zero/negative-last axes,
both noop flags and keepdims flags yield 96 synthetic graphs.
Every graph is checked by ONNX and executed twice with native
optimizer disabled and enabled: 192 actual CPU comparisons.
A distinct standard-library exact rational coordinate-group oracle
and independently computed NumPy outputs agree for all 96 cases.
No model weights, external data, service or GPU required.

For input [1,2,3,4,5,6,7,8] reshaped 2×4:

| ReduceMean, axes | noop | keepdims | Observed shape and values |
| --- | ---: | ---: | --- |
| absent or [] | 0 | 0 | scalar 9/2 |
| absent or [] | 0 | 1 | 1×1, 9/2 |
| absent or [] | 1 | either | 2×4, original eight values |
| [0] | either | 0 | 4 values 3,4,5,6 |
| [-1] | either | 1 | 2×1, values 5/2,13/2 |

This is documented operator behavior, not a runtime bug. The
native experiment uses integer inputs with exactly representable
results, not arbitrary float precision or NaN/empty-tensor cases.

```sh
python -m pip install onnx==1.22.0 onnxruntime==1.26.0 numpy==2.3.5
python -B reduce_axes_replay.py
python -S -OB -m unittest test_reduce_axes_receipt
```

The independent plan must explicitly specify shape, flattened
integer values, axes (null for absent or array), noop, keepdims
and operation. Observed output is `{"shape":[],"values":["9/2"]}`
for a scalar above. Capture exact rationals from the actual model
output independently; do not infer the approved axes from the
candidate. Pin the approved plan, then run:

```sh
python -S -B reduce_axes_receipt.py approved.json observed.json --require-plan-sha256 APPROVED_SHA256
```

Exit 0 agreement, 1 shape/value difference, 2 invalid or unavailable
evidence. The check is limited to bounded, nonempty integer-valued
tensors and exact captured rational output for the three listed
operations. It does not load models, infer graph intent, apply
floating tolerance, or replace a general ONNX validator.

[Captured actual results](reduce-axes-observed.json)
