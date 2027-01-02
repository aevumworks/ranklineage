# Bound the actual top-eigenspace leakage, not just eigenvalue counts

The [spectral cut receipt](SPECTRAL-CUT-RECEIPT.md) detects an omitted
eigenvalue outside a certified rank separation. A matching count alone
does not prove the delivered vectors span the intended eigenspace.
This extension uses exact rational arithmetic for a separate subspace
bound, for a small explicitly known symmetric matrix.

## Input and scope

Add two approved rational thresholds to the existing exact cut plan:

```json
{"matrix":[[5,0],[0,1]],"cut":3,"guard":"1/2","k":1,
 "max_gram_row_sum":"1/1000","max_leakage_sq":"1/100"}
```

The delivered JSON lists eigenvalues and their corresponding **column
vectors**, in matching order, as bounded rational strings or integers.

```json
{"values":[5],"vectors":[[1,0]]}
```

```sh
python -S -B spectral_subspace_receipt.py approved.json pairs.json --approved-sha256 APPROVED_DIGEST
```

The approved cut must separate exactly k eigenvalues above the guard;
no true eigenvalue can lie in or on the guard band. The tool then
checks the actual Gram matrix for near-orthonormality and computes an
exact upper bound on squared Frobenius projection leakage into the
unwanted eigenspace. Duplicate vectors and incorrect rank counts can
fail independently. Exit 0 matches the approved necessary rank and
subspace thresholds, 1 differs, 2 means unsupported or unavailable
evidence. This does not certify the precise individual eigenpairs or
their internal ordering within a clustered top subspace. The matrix
and delivered rationals must be admitted explicitly; no attempt to
infer values from a different matrix or rounded screenshot.

## Exact bound

Let A be symmetric, V the delivered k columns, G = V^T V, and eta the
maximum absolute row sum of G minus identity, with eta < 1. The
independent exact inertia calculation certifies every unwanted
eigenvalue lies below cut minus guard. For each delivered value lambda_i
above the upper guard, write r_i = A v_i - lambda_i v_i. In the true
unwanted eigenspace, eigenvalue separation is at least
s_i = lambda_i - (cut - guard). Thus the unwanted projection norm of
v_i is at most ||r_i||/s_i by the spectral theorem.

The Gram bound implies lambda_min(G) >= 1-eta. Orthonormalizing the
delivered span by V G^(-1/2) therefore gives

```text
sum of squared sines of principal angles
    <= sum_i (||r_i||^2 / s_i^2) / (1 - eta)
```

All values used in this bound and threshold comparisons are exact
rationals. No floating square root is needed. The reported bound can
be conservative; failure to meet a threshold does not prove the
actual subspace is wrong. Bounded 128-dimensional matrix and rational
representation/intermediate bit budgets; this is not a large sparse
eigensolver. The native probe converts actual binary64 values using
float.as_integer_ratio, not display rounding.

## Native comparison

Two SciPy versions each execute 40 actual clustered-diagonal ARPACK
calls. Ten of eighty fail the exact rank cut. All other 70 meet the
chosen Gram and leakage thresholds; largest certified squared leakage
bound approximately 4.162e-11, compared with the approved 1e-6.
For every bounded case, an independent numerical QR observation of
projection into the known diagonal complement checked the bound.
A separate exact integer non-diagonal matrix created using rational
3/5 and 4/5 rotations also passed in each version against its known
wanted/unused subspace. These numerical projection checks are controls
for this derivation, not replacements for the exact certificate.

[1.17.0 actual observation](spectral-subspace-117-observed.json) ·
[1.18.1 actual observation](spectral-subspace-118-observed.json).

The standalone unit tests include exact rotated vectors, a known
non-diagonal eigenvector, duplicate vectors, wrong rank, pin and
file-read-only controls.

```sh
python -S -B -m unittest test_spectral_subspace_receipt -v
python -B spectral_subspace_native.py
```
