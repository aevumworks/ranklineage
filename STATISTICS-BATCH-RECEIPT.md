# Run three statistics acceptance checks with one command

For evaluation pipelines that produce multiple numerical outputs, this
small stdlib-only CLI composes the existing independent receipts:

* [Rolling variance](ROLLING-VARIANCE-RECEIPT.md): integer trailing windows, missing values and explicit ddof.
* [Labeled covariance](LABELED-COVARIANCE-RECEIPT.md): three-way label alignment and a declared count correction.
* [Grouped permutations](GROUPED-PERMUTATION-RECEIPT.md): within-group membership preservation.

The individual studies used actual native library calls; these small
batch fixtures are intentionally constructed positive and negative
controls, not additional native runs. Download the source, then run:

```sh
python -S -B statistics_batch_receipt.py examples/statistics-batch/plan.json examples/statistics-batch/matching.json --require-plan-sha256 22952052ffc278c5f0fef4f18fd085e3fe2ff48947a7b793a4cb5f3323a67f11
python -S -B statistics_batch_receipt.py examples/statistics-batch/plan.json examples/statistics-batch/mismatching.json --require-plan-sha256 22952052ffc278c5f0fef4f18fd085e3fe2ff48947a7b793a4cb5f3323a67f11
```

First command exits 0; second exits 1 and identifies all three failures.
Exit 2 means required evidence is missing, unavailable, or plan invalid.
No package installation, network or producer execution is needed.

An independently approved plan is an array of {id,kind,plan}.
The observed array uses {id,observed}; order is not required to match.
All IDs must be unique and evidence for every approved check is required.
Unexpected IDs are visible and prevent acceptance. The per-check reports
retain the exact independent receipt output and limitations. This is local
validation, not proof that a producer used a particular library or inputs.
