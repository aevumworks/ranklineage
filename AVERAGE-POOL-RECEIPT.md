# Distinguish declared padding from ceil-only extension in AveragePool

[ONNX issue #9105](https://github.com/onnx/onnx/issues/9105) reports
a regression for the last partial AveragePool window. An independently
computed one-dimensional reference uses exact integer prefix sums and
rational denominators, distinguishing input samples and **declared**
zero padding from internal ceil-only window extension.

We generated 48 checker-valid single-node ONNX graphs: four combinations
of input length/kernel/stride, three padding layouts, ceil on/off,
count_include_pad on/off. Actual ONNX 1.23.2 reference and CPU ONNX
Runtime 1.31.0 match all 48. ONNX 1.24.0 reference has five mismatches,
while the same CPU runtime matches all 48 again. No graph optimization,
model weights, live inference service or network access during evaluation.
Measured numeric outputs are independently rounded to float32 and
compared exactly to the 1D reference in these small synthetic cases.

```python
from average_pool_receipt import windows,review
p = {"values":[2,4,8],"kernel":2,"stride":2,"pads":[0,0],
     "ceil_mode":True,"count_include_pad":True}
assert review(p, [[3,1],[8,1]])["matched"]
assert not review(p, [[3,1],[4,1]])["matched"]
assert windows(p)[1]["denominator"] == 1
```

The separate explicit `pads=[0,1]` case legitimately divides the final
window by two, not one. This policy applies only to nonempty 1D input and
output, one channel vector of bounded integers, positive kernel/stride
and nonnegative declared pads smaller than the kernel; no dilation,
auto_pad, other ranks, or floating-input generalization.

```sh
python -S -B average_pool_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

Observed vectors use literal rational pairs `[numerator,denominator]`.
A rounded float is not automatically equal to an exact rational; the
receipt does not apply a tolerance or decode tensors. Exit 0 exact,
1 mismatch, 2 unavailable/unsupported. No files written, no provider
requests, no claim to prove the original capture. The native replay
separately validates actual output shape (1,1,n) and float32 projection.

Reproduce: install `onnx==1.23.2` or `onnx==1.24.0`, together with
`onnxruntime==1.31.0 numpy==2.6.0`, then run
`python -B average_pool_replay.py`.

For another checker-valid ONNX inference discrepancy involving broadcast
shapes, see [Causal mask receipt](CAUSAL-MASK-RECEIPT.md).
