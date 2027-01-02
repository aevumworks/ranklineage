# Explicit orthonormal Fourier energy and Parseval receipt

[scikit-image #8479](https://github.com/scikit-image/scikit-image/issues/8479)
reports that inferring full versus real-half spectrum from equal axis
lengths gives incorrect image energy. Original width parity is not
recoverable from the half-spectrum width alone. In a real half
spectrum only the DC and, for even original width, Nyquist column count
once; other columns count twice.

Actual scikit-image 0.26.0, NumPy 2.6.0: 9 small rectangular, square,
degenerate-axis, odd/even image shapes × 4 integer inputs (constant,
impulse, alternating and ramp) × full/half unitary FFT = 72 actual calls.
Independent spatial sum of squared Python integers is the expected
energy. Native full errors 21/36, native half errors 15/36; explicit
layout/original shape calculation matches 72/72 within relative
1e-12 / absolute 1e-10. No deblurring restoration run or upstream
patch claim.

Use `energy(spectrum, original_shape, "full")` or
`energy(spectrum, original_shape, "real_half")` on an orthonormally
scaled 2-D transform. The helper expects the declared valid full
or real-input half layout; it does not reconstruct missing phases,
validate Hermitian symmetry or infer normalization.

## Actual file acceptance

The independent integer source raster and explicit shape/layout are
pinned. Delivered JSON holds finite real/imaginary pairs. Compare
weighted energy against the exact spatial integer sum. This checks
energy conservation, **not** uniqueness of image or spectrum.

```sh
python -S -B spectral_energy_receipt.py spectral-energy-demo/plan.json spectral-energy-demo/actual.json --plan-sha256 378806496f1682c32d332407ded52bda7593b1082e3ddd52216472454ae96608
python -S -B spectral_energy_receipt.py spectral-energy-demo/plan.json spectral-energy-demo/wrong.json --plan-sha256 378806496f1682c32d332407ded52bda7593b1082e3ddd52216472454ae96608
```

Actual native alternating image half transform exits 0; a half-amplitude
variant exits 1. Malformed input/pin exits 2. Four stdlib tests and
native replay on pinned packages, with no image data fetched.

For small fixtures where equal energy is insufficient, see [Independent Fourier coefficient identity](SPECTRAL-IDENTITY-RECEIPT.md).
