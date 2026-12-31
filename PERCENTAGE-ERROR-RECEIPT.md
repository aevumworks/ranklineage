# Forecast evaluation: different percentage denominators, different winners

A percentage error is not a single measure. On a fixed approved roster,
nonzero-only mean absolute percentage error (MAPE) gives each nonzero
actual value equal row weight, a declared positive denominator floor
includes all rows, and weighted absolute percentage error (WAPE) uses
the total absolute target magnitude. Zero-target policy and aggregation
must be explicit. A zero denominator makes the relevant metric
unavailable, not a perfect score. These are distinct known conventions,
not a new forecasting algorithm. The [scikit-learn MAPE documentation](https://scikit-learn.org/1.8/modules/generated/sklearn.metrics.mean_absolute_percentage_error.html) discusses its small denominator floor; our nonzero-only policy invokes it only after explicitly selecting nonzero rows. We do not equate the library's zero handling to this policy.

In 12 synthetic four-row cohorts, the exact Fraction receipt and native
scikit-learn 1.8.0/NumPy 2.3.5 reproduced 108 metric comparisons.
The MAPE-nonzero and WAPE-all winners differ in all 12 cohorts.

The actual bundled [scikit-learn Diabetes regression dataset](https://scikit-learn.org/1.8/modules/generated/sklearn.datasets.load_diabetes.html) was also used
with four fixed random train/test partitions and Ridge, 5-neighbor
regression and a median baseline. Each held-out set has 111 rows; model
predictions are explicitly captured to eight decimal places and reused
unchanged for the two scores. In 24 native/exact comparisons all scores
agree within the declared tolerance; **2 of 4** splits change the winner
between MAPE and WAPE (seeds 3 and 42: kNN versus Ridge). This is a small
regression evaluation, not a clinical or production forecast. Models,
predictions and row membership stay fixed within each split.

See [frozen evidence](percentage-error-observed.json).
The local CLI requires a pinned independent plan with literal row IDs,
truth decimal strings, model roster, selected metric and positive floor.
Example:
```json
{"truth":[{"id":"a","value":"0"},{"id":"b","value":"100"}],"models":["A"],"metric":"wape_all","floor":"1"}
```
Observations:
```json
[{"model":"A","rows":[{"id":"a","value":"1"},{"id":"b","value":"95"}]}]
```
```sh
python -S -B percentage_error_receipt.py plan.json observations.json --require-plan-sha256 APPROVED_DIGEST
```
Exit 0 selected result available, 2 unavailable, invalid or mismatched
roster. The reader does not train or modify files. Explicit bounded
literal decimal input, at most 512 rows and 32 models; equal row sets
are enforced by ID, not order. No metric is universally preferred.
Native replay: `python -B percentage_error_replay.py` with pinned libraries.

## One-command offline trial with actual captured predictions

```sh
python -S -B try_percentage_error.py
```

No model, API or package installation. The pinned [captured seed 3
roster](percentage-trial-captured.json) has 111 held-out rows and three
actual model outputs with eight-decimal literal capture, plus native
metrics at six decimal places. The trial independently recomputes the
scores from those rows using the actual CLI and checks six verdicts,
including reorder invariance, missing row, and wrong approval pin. The
MAPE winner is kNN, WAPE is Ridge. It does not train models or alter
inputs. [Observed replay](percentage-trial-observed.json). To regenerate
the original public toy-data capture with pinned native libraries:
`python -B capture_percentage_trial.py` (stdout only).

The captured fixture is byte-pinned, including its final LF. An isolated
Git checkout with `core.autocrlf=true` reproduced the Windows CI
failure: the capture became 15,172 bytes instead of the approved 15,171,
although the JSON values were unchanged. The path-specific `-text`
attribute preserves the approved digest without changing the receipt's
pin or accepting translated bytes. The source ZIP trial is unchanged.

A repository-level `python -S -B audit_pinned_fixtures.py` check now runs
before the Linux CI offline suite. It compares tracked index bytes to literal
64-hex digests in tracked Python source, and checks matching JSON/CSV/SSE/TXT
fixtures' explicit Git attributes and working bytes. It is a conservative
heuristic for literal pins, not a general parser of computed/external
digests. All 23 currently matched files passed. Its isolated native Git
regression reproduces a translated checkout, detects the missing rule,
and proves the same initial fixture digest passes with `-text`.

CI also requires the separately reviewed [23-file roster](pinned-fixture-roster.json),
so changing or removing one index blob cannot silently shrink the discovered
set. A native Git regression replaces one of two pinned files: discovery
alone still passes the remaining file; the approved roster detects the loss.
New or deliberately changed captures require a reviewed roster update.
This is a repository-local consistency contract, not a signature.
