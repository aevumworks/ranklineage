# Grouped extrema and ordered first/last: minimum evidence counts

[Apache Arrow #56404](https://github.com/apache/arrow/issues/56404) reports
that grouped extrema and first/last ignore min_count. We independently
ran PyArrow 25.0.1 and 27.0.0 on a synthetic 12-row interleaved roster
with five groups including an entirely null group, using an unchunked
and a four-chunk representation, five minimum counts (0–4), and
skip_nulls=true. Both versions produced 108 wrong field results out of
350 group-field comparisons (including correct non-null counts). Scalar
native calls on each independently selected group agreed with the
Python integer oracle in all 350 comparisons per version. A mask
based on independently counted input rows, not on the observed
aggregate's own counts, also agreed in every case.

Example: group b contains 4 and null; min_count=2 should leave all six
aggregate fields null (the two struct fields have null children).
Both native grouped versions instead return 4 for the four scalar
extrema/first/last fields and non-null children in both structs.

## Read-only result acceptance

The approved JSON plan specifies an ordered list of [group, value]
rows, min_count, and skip_nulls=true, with signed 64-bit integers or
null, and nonempty string group identities. A result is a JSON list
of rows with group, count, min, max, min_max, first, last and first_last.
The two struct fields must have precisely their named children
(min/max and first/last). Output group ordering is irrelevant;
input row order is authoritative for first/last. Zero or insufficient
valid values require scalar nulls and struct children null.
The checker compares exact group identity, count, result shape
and values, including bool/null distinctions and missing/extra groups.

```sh
python -S -B group_min_count_receipt.py approved.json observed.json \
  --require-approved-sha256 <independently-approved-plan-digest>
```

Exit 0 verified; 1 mismatch; 2 unsupported or invalid evidence.
It never modifies the source or output. This is not a generalized
Arrow aggregator, support for skip_nulls=false, floating-point
statistics, parallel first/last ordering, or a production repair
utility. Input identities are included in mismatch reports. The
native replay's masking step is only a controlled comparison; all
above-threshold values are independently checked too.

```sh
python -S -B -m unittest test_group_min_count_receipt -v
python -m pip install pyarrow==27.0.0
python -B group_min_count_replay.py
```

[25.0.1 report](group-min-count-25-observed.json) ·
[27.0.0 report](group-min-count-27-observed.json)

## Large roster memory

Accumulate just the exact non-null count, minimum, maximum, first and
last value per group. Once the input has been completely validated the
accumulator is replaced by the final result in source group order. No
list of all contributing values is needed.

Local CPython 3.12 control: 100,000 interleaved rows with nulls and
min_count=4, preallocated input, full output equality against de4a29d.
Medians of three computations and additional peak traced allocation:

| Groups | Before | After | Traced bytes before | After |
|---:|---:|---:|---:|---:|
| 1 | 35.38 ms | 41.40 ms | 801236 | 432 |
| 16 | 41.70 ms | 36.80 ms | 853032 | 4360 |
| 1,000 | 46.73 ms | 41.56 ms | 1592992 | 651488 |
| 10,000 | 75.76 ms | 73.85 ms | 8650992 | 6593072 |

This measures the independent verifier's aggregation, not total process
RSS, JSON parsing or PyArrow speed. The single-group case trades some
runtime for substantially lower working memory. Ordered/null/64-bit
boundaries remain checked against a separate materialized oracle.
