# Softmax opset migration: unchanged shapes can hide different probabilities

The official [ONNX Softmax operator versions](https://onnx.ai/onnx/operators/onnx__Softmax.html)
have different normalization semantics: version 11 coerces the tensor
to two dimensions around the selected axis and normalizes the suffix;
version 13 normalizes the actual selected axis. The default axis also
changes from 1 to -1. An ONNX model can keep exactly the same input
and output shape when an opset header is changed, but produce a
different probability distribution.

## Native CPU migration experiment

ONNX 1.22.0 / ONNX Runtime 1.26.0 / NumPy 2.3.5. Three fictional
integer-valued float32 tensors of ranks 2, 3, and 4, all explicit
nonnegative axes plus omitted and -1, produce 15 base graphs.
For each, evaluate original opset 11, naïvely relabeled opset 13
with the same node declaration, and the actual
`onnx.version_converter.convert_version(model,13)` graph. Both
CPU optimization modes are executed (90 actual runtime controls).
Every graph passes the ONNX checker.

All outputs retain the same shape. **Eight of 15** naive migrations
change probabilities (largest observed element difference 0.918124).
The official converter's output agrees with the original in all
15 cases within absolute 1e-6 tolerance in this native experiment,
including when it inserts Shape, Flatten, Softmax and Reshape.
The fixed standard-library stable-exp grouping reference and a
separate NumPy vectorized implementation agree with the respective
native operator semantics.

For a rank-3 2×2×2 tensor of zeros and omitted axis, legacy behavior
assigns 1/4 to each element (normalize four elements of each batch).
The newer default assigns 1/2 (normalize two elements on the last
axis). Identical shape, both valid-looking probability tensors.
This simple independent zero control is tested separately.

This is documented operator behavior, not a bug in ONNX or an
argument against the native converter. It does not prove every
converter/operator/model migration is safe. Input fixtures are
small and synthetic, no GPU, model weights or external data.

```sh
python -m pip install onnx==1.22.0 onnxruntime==1.26.0 numpy==2.3.5
python -B softmax_migration_replay.py
python -S -OB -m unittest test_softmax_migration_receipt
```

The pure caller-side receipt requires an independently approved plan
with shape, flattened values, axis (null when omitted) and opset
(11 or 13). The observation contains shape and flattened probabilities.
It compares the selected output with stable-exp reference at absolute
1e-6 tolerance; use the old plan to accept the candidate migration.

```sh
python -S -B softmax_migration_receipt.py approved.json observed.json --require-plan-sha256 APPROVED_SHA256
```

The tool is bounded to nonempty rank 2–5, at most 100,000 finite
input positions with values in [-1000,1000]. It does not load or
modify models, validate arbitrary tensor types, infer intended axes,
or claim every tolerance is appropriate for every model.

[Actual native result](softmax-migration-observed.json).
