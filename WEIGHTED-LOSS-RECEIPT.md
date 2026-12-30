# Identical numeric loss tensors can have different weighted means

The [ONNX NegativeLogLikelihoodLoss operator](https://onnx.ai/onnx/operators/onnx__NegativeLogLikelihoodLoss.html)
uses the effective class-weight sum when class weights are supplied, with
ignored targets contributing neither loss nor weight. An unreduced tensor
alone cannot distinguish true zero loss, zero-weight loss and ignored
positions.

Actual ONNX 1.24.0 ReferenceEvaluator and ONNX Runtime 1.31.1 CPU
(opset 22, NumPy 2.3.5) executed six checker-valid fictional cases,
three reductions and two engines: 36 calculations. These are synthetic
numeric diagnostic inputs, not normalized model probabilities or a model
accuracy estimate. Class weights [0,1,4], ignore_index -100, identical
authored scores yield:

| Targets | Numeric unreduced loss | Effective weight | Weighted mean |
|---|---|---:|---:|
| [-100,0,1,2] | [0,0,0,2] | 5 | 2/5 |
| [2,1,1,2] | [0,0,0,2] | 10 | 1/5 |
| [-100,0,0,-100] | [0,0,0,0] | 0 | undefined |
| [1,1,1] (all zero loss) | [0,0,0] | 3 | 0 |

The A/B tensors are numerically identical, not necessarily bitwise
identical: the reference evaluator has a different signed-zero count.
Both engines returned the expected finite means within float32
precision, and NaN for the zero-weight nonempty controls. Splitting A
into the first two and final two targets leaves the global exact
numerator/weight unchanged (2/5); the first nonempty subbatch has zero
effective weight. The unweighted mean of the A/B loss values is 1/2
for both; it is not the intended weighted objective.

The independent receipt separately pins the ordered target roster,
explicit ignore sentinel, class weights and expected shape. It compares
already-weighted unreduced float32 values by literal finite decimal
evidence; zero-effective-weight elements must have numerical zero losses.
It sums these values **without multiplying a second time**, and sums the
independently approved effective class weights. A zero denominator is
undefined even for a nonempty tensor; a real weighted zero must retain
its positive denominator. Missing/unavailable output fails the receipt.

```json
{"class_weights":["0","1","4"],"ignore_index":-100,"batches":[{"id":"a","shape":[4],"targets":[-100,0,1,2]}]}
```

Observation.json:

```json
[{"id":"a","state":"returned","shape":[4],"dtype":"float32","values":["0","0","0","2"]}]
```

```sh
python -S -B weighted_loss_receipt.py plan.json observation.json \
  --require-plan-sha256 <approved-plan-digest>
```

Exit 0 = valid matching evidence under this declared weighting policy
(including an explicitly undefined zero denominator); 1 = mismatch;
2 = malformed/unsupported evidence. No files are changed. The exact
rational arithmetic uses supplied decimal weight/loss strings as the
contract, so retain the actual binary weight values as exact decimal
expansions if that fidelity is required. The native replay compares
engine means within 1e-7 for these particular float32 fixtures, not a
general error bound. This checker does not verify arbitrary model
outputs, signed-zero bit patterns, per-sample weights, normalization
or honest target capture. The earlier [unweighted loss receipt](EMPTY-BATCH-LOSS-RECEIPT.md)
remains unchanged.

```sh
python -m pip install onnx==1.24.0 onnxruntime==1.31.1 numpy==2.3.5
python -B weighted_loss_replay.py
python -S -B -m unittest test_weighted_loss_receipt -v
```

[Recorded native evidence](weighted-loss-observed.json).

For a distinct denominator error in partial ONNX pooling windows, see
[AveragePool receipt](AVERAGE-POOL-RECEIPT.md).

### Exact aggregate calculation without a full effective-weight or loss list

Class target multiplicities determine the exact weight denominator.
Ignored targets remain separate from valid zero-weight classes.
Returned fixed-decimal losses are parsed and checked in order, with
at most 256 distinct literal values cached per batch; repeats are
summed by multiplicity and other values use exact rational addition.
All scalars are still validated, including a malformed value after an
earlier zero-weight mismatch. No second weighting is applied.

Against `0a1b2b9`, two synthetic 100,000-element rosters with targets
cycling through ignored, class 0, class 1 and class 2 (weights 0, 1/4,
9/8) produced identical complete receipts. Already-weighted values
at ignored or zero-weight positions are zero; class 1/2 values are
1.125/0.125 in the repeated case, and index + 0.125 in the
high-cardinality case. Python 3.12 local measurements, inputs already
allocated:

| Case | Before peak | After peak | Before median | After median |
| --- | ---: | ---: | ---: | ---: |
| Repeated | 7,603,758 B | 3,258 B | 0.677 s | 0.066 s |
| High-cardinality | 9,203,214 B | 36,266 B | 0.576 s | 0.329 s |

Medians of three runs include receipt validation and aggregation,
not model inference, input parsing or total process memory. Independent
rational-sum controls cross the cache boundary, and the existing
native NLL fixture remains an independent reduction oracle.
