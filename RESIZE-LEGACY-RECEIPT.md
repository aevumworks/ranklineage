# Verify the sampled coordinate, not just output shape

When migrating an older nearest-neighbour ONNX resize operation, matching tensor dimensions is not evidence of matching sampled pixels. The [ONNX Resize 10/11 change](https://onnx.ai/onnx/operators/text_diff_Resize_10_11.html) adds coordinate and nearest-rounding declarations. The old behavior here is an **observed ONNX Runtime CPU contract**: asymmetric coordinates, ceil for a downsampled axis, floor for an upsampled axis, clamped to valid input positions. It is not a universal interpretation of the older specification.

Using ONNX 1.22.0, ONNX Runtime 1.26.0 and NumPy 2.3.5, nine original tiny index-image cases each run four graphs with and without optimisation (72 runs). All graph checks succeed. The actual version converter to opset 11 changes five of nine sampled rosters despite the same shapes. An explicit separate resize along each axis restores all nine tested rosters, including mixed up/down scaling where a global nearest rounding setting cannot express the tested policy. This is a bounded functional compatibility observation, not an assertion about other versions, execution providers, interpolation modes or whole models.

For scale 0.75 on an eight-element ramp, the native original selects `[0,2,3,4,6,7]`; the converted output is `[0,1,3,4,5,7]`. The independently declared contract compares every output position, not merely shape or summary. [Recorded results](resize-legacy-observed.json).

```sh
python -S -B -m unittest test_resize_legacy_receipt
python -B resize_legacy_replay.py
python -S -B resize_legacy_receipt.py approved.json observed.json --require-plan-sha256 HEX
```

The native replay requires the three pinned packages. The receipt requires only Python. The approved object contains `shape`, `scales`, and flat row-major integer `values`; the independently captured receiver object contains `shape` and flat `values`. Use only exact integer diagnostic images and the explicit supported scale set. The receipt does not parse ONNX model files or change them. Exit 0 means the declared invariant matches; 1 means mismatch; 2 means unavailable/invalid evidence. Source digest must come from retained approved bytes. Do not use the receipt for untested interpolation, arbitrary scales, real-valued signals or general model equivalence.
