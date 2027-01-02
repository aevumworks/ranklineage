# Same Fourier energy does not prove coefficient identity

[Parseval receipt](SPECTRAL-ENERGY-RECEIPT.md) checks energy with
explicit original dimensions and full/real-half layout. But a sign
change or spatial cyclic shift can preserve energy while changing
the actual signal. This small-fixture reference tests the actual
frequency coefficients rather than just their weighted squared sum.

Actual scikit-image 0.26.0 / NumPy 2.6.0:
six shapes × two integer patterns × two transform layouts × three
candidate rasters (correct, sign reversal, one-row cyclic shift).
All 72 actual unitary FFTs passed the energy check; only the 24 correct
rasters pass the independent coefficient check. All 48 changed rasters
are detected even though their energy is preserved. These are invented
controls, not a claim of a new scikit-image FFT defect.

The independent separable direct DFT uses Python stdlib math,
unshifted frequency index order, the declared original shape,
unitary normalization, and an explicit tolerance of
1e-10 times max(1, square root of source energy).
Bounded to 64 × 64 integer input fixtures, not a general production FFT
replacement or formal interval arithmetic.

## Actual file comparison

```sh
python -S -B spectral_identity_receipt.py spectral-identity-demo/plan.json spectral-identity-demo/actual.json --plan-sha256 11aaf07d3ef2ebd49bdc2624c19a561f675bb55a601612b8a84409b767884e66
python -S -B spectral_identity_receipt.py spectral-identity-demo/plan.json spectral-identity-demo/shifted.json --plan-sha256 11aaf07d3ef2ebd49bdc2624c19a561f675bb55a601612b8a84409b767884e66
```

Both files are native real-half FFTs; first exits 0, second 1 despite
matching energy. Bad plan or malformed evidence exits 2. Output reports
wrong coefficient index pairs and maximum residual. Original files
remain unchanged. Eight offline tests across energy and identity;
actual native replay compared in CI.
