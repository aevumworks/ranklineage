# Verify sample identity before scoring a spreadsheet

Excel is often an intermediary for predictions and labels. Numeric identifiers
are not measurements: storing them as numeric cells can round distinct
identifiers to the same value. Matching row count and unchanged predicted
values do not prove that the same observations were scored.

## Reproduce locally

```sh
python -m pip install pandas==2.2.3 openpyxl==3.1.5 scikit-learn==1.8.0 numpy==2.3.5
python -B spreadsheet_evaluation_replay.py
python -S -B -m unittest test_spreadsheet_evaluation_replay
```

No external data, trained model download, or API is needed. The bundled
scikit-learn Digits data is split using four fixed seeds, and KNN (3 or 9
neighbors) is fitted on each training set. The independent approved table
contains 540 test IDs and their exact rational vote probabilities. Each model
writes four actual XLSX workbooks: ordinary/large consecutive IDs, numeric/text
cell representation. openpyxl reads the resulting cells before pandas joins
the predictions to the original labels. Nothing is rounded in the vote columns.

| Actual deliveries | Exact IDs and votes | One-to-one join | Joined rows |
|---|---:|---:|---:|
| Ordinary numeric IDs | 8/8 | 8/8 | 540 each |
| Ordinary text IDs | 8/8 | 8/8 | 540 each |
| Large text IDs | 8/8 | 8/8 | 540 each |
| Large numeric IDs | 0/8 | 0/8 | 540 each |

The large IDs start at 2^53 + 2. Every numeric workbook loses 270 distinct
keys and duplicates 270 others, yet the unvalidated inner join retains 540 rows.
All eight unvalidated scores change; the largest observed accuracy drop is
44.81 percentage points. In the seed-0, k=3 example, accuracy moves from
98.52% to 53.70%. Model parameters and vote arrays are identical. These are
specific synthetic identifier choices on the pinned writer/reader pipeline;
they do not establish a general accuracy loss for real spreadsheets.

[Full captured observations](spreadsheet-evaluation-observed.json).

## Apply the existing receipts

Preserve stable identifiers as literal text before export, not by formatting
already-rounded values. Read the final artifact with an appropriate reader.
Reject missing, extra or duplicate IDs independently of aggregate counts,
and verify a one-to-one join before scoring. The existing
[class-probability receipt](class_probability_receipt.py) compares keyed rows
and named class probabilities, refusing duplicate IDs. For an example with
valid reorderings, see `test_class_probability_receipt.py`.
Do not treat the naive joined score as valid when any identity gate fails.
