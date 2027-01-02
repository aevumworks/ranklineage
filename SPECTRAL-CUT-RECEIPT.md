# Converged eigenpairs are not necessarily the requested largest set

[Exact rational subspace leakage receipt](SPECTRAL-SUBSPACE-RECEIPT.md) extends the rank cut with a Gram and residual bound on the delivered top eigenspace.

[SciPy #26112](https://github.com/scipy/scipy/issues/26112) reports an
eigensolver returning a wrong top-k set despite small relative residuals.
We reproduced the distinction on 100×100 invented diagonal matrices with
exact integer spectra and a tight top cluster, not the external reported
dataset.

The independent Python-only receipt uses Sylvester's law of inertia:
exact rational symmetric congruence elimination counts eigenvalues above,
below and equal to a cut; zero diagonals use a two-by-two pivot when
necessary. A positive guard band must contain no eigenvalues, and
exactly k must lie above it. The reported eigenvalue list must have k
entries above the guard. This necessary rank-cut check detects obvious
missing top eigenvalues without trusting residuals. It does **not**
certify eigenvector orthogonality or exact eigenvalue multiplicities when
the cut check passes.

```json
{"matrix":[[4,1],[1,4]],"cut":4,"guard":"1/4","k":1}
```

Pin the approved matrix/guard JSON separately; returned JSON is an array
of exact decimal strings or integers from the observed solver output.

```sh
python -S -B spectral_cut_receipt.py approved.json returned.json --approved-sha256 APPROVED_DIGEST
```

Exit 0 matches necessary cut count, 1 mismatch, 2 unavailable evidence:
non-symmetric matrix, ambiguous cut, or exceeded exact arithmetic
budget. Maximum 128 rows, bounded rational inputs and intermediate bit
length; this is not a large sparse matrix solver.

## Actual native experiments

Two SciPy versions, two cluster gaps, two subspace sizes, five fixed
start vectors and two tolerances: 40 actual calls per version.
At 1e-6 tolerance, 5 of 20 each return a lower eigenvalue below the
certified gap despite relative residuals within the requested tolerance.
At 1e-10, all 20 each pass this particular necessary guard check.
No universal claim that tighter tolerance resolves every matrix.

[1.17.0 captures](spectral-cut-117-observed.json) ·
[1.18.1 captures](spectral-cut-118-observed.json).

```sh
python -S -B -m unittest test_spectral_cut_receipt -v
python -B spectral_cut_native.py
```

Independent exact tests use known congruence spectra, negative, positive,
zero and two-by-two pivots. The native study separately records residual
and orthogonality observations. Only fictional matrices are used.
