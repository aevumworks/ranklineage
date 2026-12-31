# Nonnegative integer image overlap receipt

[scikit-image #8487](https://github.com/scikit-image/scikit-image/issues/8487) reports that Manders overlap can depend on integer dtype, even returning a value greater than one. This matters in quantitative image analysis, where a plausible score may still be wrong.

For approved flattened, aligned nonnegative integer channels `first` and `second`, one explicit boolean `mask`, and a bounded absolute tolerance represented as canonical `float.hex()`, the dependency-free verifier computes exact integer dot products and energies. Squared overlap is the exact fraction `dot²/(first_energy*second_energy)`; the reported coefficient is the square root converted to binary64. Reject zero selected energy rather than assign a value. Capture the actual result as `{"overlap_hex":"0x..."}` or `null` for a nonfinite result. The check reports material discrepancies separately from literal excursions beyond [0,1]; tiny floating-point excursions may pass the approved tolerance but remain visible. It checks neither registration of the source images nor the scientific appropriateness of the mask.

```sh
python -S -B manders_overlap_receipt.py plan.json actual.json --plan-sha256 APPROVED_SHA256
python -S -B -m unittest test_manders_overlap_receipt
```

Exit 0 matches the approved calculation, 1 mismatch/nonfinite, 2 unavailable or invalid evidence. No image or data is edited.

## Native synthetic calibration

Actual scikit-image 0.25.2 and 0.26.0 with NumPy 2.3.5 each ran 96 cases: four patterns, three intensity scales (all integer samples within uint8), two masks and four dtypes. Per version, 14/24 uint8 scores matched, seven differed within the unit interval and three were outside it. All 72 uint16, int32 and float64 controls matched at absolute tolerance 1e-12. These are small bounded synthetic images, not a universal estimate or an upstream fix.

```sh
python -m pip install scikit-image==0.26.0 numpy==2.3.5
python -B manders_overlap_native.py
```

[0.25.2](manders-0252.json), [0.26.0](manders-0260.json).
