# Score a binary segmentation batch without allocating rasters

This dependency-free command combines strict RLE validation, exact
image-identity joins and integer threshold scoring, building on the
[actual MLE-Bench grader replay](SALT-MASK-REPLAY.md) and
[shared decoder validation](SALT-RLE-REPLAY.md). It uses the complete
independently pinned truth roster, rejects missing/extra/duplicate rows
or conflicting dimensions, and never drops a malformed row to produce a
partial average.

It sweeps half-open linear foreground intervals rather than allocating
height × width arrays. Every pixel is interpreted according to the
explicit top-down, left-right, 1-indexed RLE convention. The score is
ten equally weighted strict IoU thresholds, 0.50 to 0.95. Two empty masks
score 1. The calculation uses integer arithmetic, and the mean is
returned as an exact numerator/denominator. No NumPy, SDK or model run.

## Try locally

Run from the repository root with Python 3.10+:

```sh
python -S -B binary_mask_score.py examples/mask-truth.json examples/mask-prediction.json --require-reference-sha256 541da3b19e5cd441c71799ae3321c8c4ee9dd3aef8e035be6a95442afdd94259
```

The three invented rows score 30/30 despite different ordering. Swap
the prediction file for `examples/mask-swapped-prediction.json`:
the identical foreground-pixel totals and image identities score only
10/30 because the two nonempty masks were assigned to the wrong images.
Exit 0 means a complete valid score was computed, **not** that the
predictions are accurate. Exit 2 means score unavailable; no partial
result is emitted. The report includes per-image contingency counts,
actual submitted file SHA-256, and the pinned truth SHA-256.

Use the JSON envelope in the examples (each row contains id, height,
width and RLE string), independently pin the exact truth file before
scoring and optionally supply `--require-prediction-sha256`. The truth
and prediction envelopes have different schema identities.
The evaluation is for ordinary bounded binary RLE only; no arbitrary
image decoders, multiclass/instance masks, inference, provenance
authentication, or other overlap policies. It does not assess
whether the pinned labels are correct.

## Verification scope

The standard-library tests exhaust every tiny 2×2 mask pair, check
strict parsing and same-area swapped predictions, and exercise a sparse
16-million-pixel logical raster with no pixel array. The native NumPy
replay additionally encodes and compares all 608 actual grader-control
masks against the interval scorer, including 101×101 threshold boundaries.
The existing upstream candidate and interval scorer agree in every
tested case. The benchmark source and the data are separately scoped:
the 608 cases are invented, not actual model predictions.
