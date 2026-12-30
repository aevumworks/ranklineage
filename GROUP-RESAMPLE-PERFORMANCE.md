# Exact dense grouped bootstrap by integer polynomial packing

For the existing whole-group paired micro-accuracy sensitivity receipt,
let the signed correct-count difference of a group be d and its
multiplicity c_d. The distribution after n labeled draws is the
coefficient vector of

    (sum c_d * x^(d - min(d)))^n.

Use a radix strictly greater than n^n, the total count of labeled draws.
Every coefficient in the final polynomial is at most this total, so
integer exponentiation of the radix-packed polynomial has no inter-slot
carries. A coefficient at index i represents signed difference
n * min(d) + i. Sum coefficients by sign as before. Existing sparse
convolution remains for wide/sparse or very small supports; this is not
an approximation, and repeated deltas retain their original multiplicity.

For 50 groups with differences -24 through 25, group sizes
max(abs(d), 1), a_only=max(d,0), b_only=max(-d,0), the complete old/new
reports were identical. Python 3.12.16, three alternating runs:
median 1.228 s → 0.0403 s (30.4x). For the sparse control
[-450, 450] + [0]*48, both retain the sparse algorithm and take about
2–3 ms. The dense packed route is selected only for at least eight
distinct differences, with span at most twice the distinct count.
These are local synthetic workloads, not universal speed guarantees.

```sh
python -B -m unittest test_group_resample -v
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python -B digits_group_resample.py
```

The independent test includes 23 dense/sparse explicit distributions,
including all-positive, all-negative, mixed, repeated and wide supports.
The previous 780 small direct labeled-draw comparisons are unchanged,
and the actual scikit-learn digits replay retains its frozen output.
This calculation measures empirical ordered-group resampling sensitivity;
it is not an inferential probability, confidence interval or p-value.
