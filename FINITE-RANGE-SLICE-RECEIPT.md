# Exact finite progression slices without materializing samples

A symbolic range can represent more rows than memory or a signed machine
length can hold. Integer slicing is a metadata operation; rounding the
count in floating point can omit real members. [SymPy #32183](https://github.com/sympy/sympy/issues/32183)
includes an ordinary large `Range` slicing example.

The standard-library receipt computes finite integer sequence cardinality
and exact normalized slice indices, then compares first/last/stride/count
with an observed producer descriptor and its declared count. Empty and
singleton ranges compare by sequence semantics (stride is not observable
for fewer than two members). It never enumerates the huge progression.
Scope: finite integer start/stop/step, finite or omitted slice indices,
nonzero integer steps, bounded 1024-bit descriptors. Symbolic/infinite
ranges and general set intersections are not supported.

```sh
python -S -B finite_range_slice_receipt.py examples/finite-range-slice/plan.json --plan-sha256 65230f0fcb0d2906bc4a7a63111865ca4d1946473d58a11eedce7f04cd6a84b4
python -S -B finite_range_slice_receipt.py examples/finite-range-slice/plan.json examples/finite-range-slice/native.json --plan-sha256 65230f0fcb0d2906bc4a7a63111865ca4d1946473d58a11eedce7f04cd6a84b4
```

The first command returns an exact sliced descriptor/count. The second
has exit 1: the native example loses two members. Replace `native.json`
with `exact.json` for exit 0. Invalid evidence exits 2. No source file is
changed. The descriptor can be converted to a local Python `range` or
read as an arithmetic progression without allocating its members.

Both SymPy 1.13.3 and 1.14.0 ran 108 ordinary symbolic finite slice
operations each across small/large signed progressions, six slice forms
and several bounds above 2^53. Each produced 21 completed but numerically
incorrect sequence descriptors and six `IndexError` results on valid
inputs; all 108 independent exact controls agreed with Python range
slice descriptors, without calling `len` on enormous ranges.

```sh
python -S -B -m unittest test_finite_range_slice_receipt
python -B finite_range_slice_native.py
```

[1.13.3 capture](finite-range-1133-observed.json), [1.14.0 capture](finite-range-1140-observed.json).
