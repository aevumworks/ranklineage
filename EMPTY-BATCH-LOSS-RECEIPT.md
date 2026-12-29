# A returned numeric zero is not an evaluated sample

[ONNX issue #9185](https://github.com/onnx/onnx/issues/9185) reports
a reference evaluator failure for a rank-two zero batch in
NegativeLogLikelihoodLoss. Actual ONNX 1.24.0 ReferenceEvaluator and
ONNX Runtime 1.31.1 CPU, NumPy 2.3.5, opset 22, were independently
evaluated on six checker-valid fictional shapes (four with zero elements
in the target and two nonempty), three reduction modes and two engines:
36 native calculations.

| Empty batch calculation | ReferenceEvaluator | CPU Runtime |
| --- | --- | --- |
| reduction=none | 3 returned exact empty shapes, 1 unavailable | 4 returned exact empty shapes |
| reduction=sum | 3 zero, 1 unavailable | 4 zero |
| reduction=mean | 3 NaN, 1 unavailable | 4 numeric zero |

The four means from the CPU provider are numeric zeros, yet have no
underlying target elements. The two nonempty batches have 2 and 6
elements and agree across both engines. The unweighted mean of six CPU
batch means is 11/48 (about 0.22917), while the exact loss sum divided
by the eight actual target elements is 7/8 (0.875). These inputs are
fictional nonpositive grid scores, not a trained model evaluation or
accuracy estimate. The empty-mean convention is not labeled an engine
defect: the consumer must specify its aggregation policy independently.

## Receipt: retain the expected tensor roster, shape and denominator

The dependency-free checker uses an independently approved ordered batch
roster, exact output tensor shape (including zero axes), float32 type,
and literal finite loss values from the **unreduced** output. It computes
the exact unweighted per-element sum and denominator; it does not average
batch means. A missing, unavailable or wrong-shaped output fails the
receipt even if the expected number of elements was zero. An all-empty
verified roster has a defined sum of zero but an undefined mean, not a
reported zero loss.

Example approved plan:

```json
{"batches":[{"id":"a","shape":[0,3]},{"id":"b","shape":[2]}]}
```

Separate observed evidence:

```json
[{"id":"a","state":"returned","shape":[0,3],"dtype":"float32","values":[]},{"id":"b","state":"returned","shape":[2],"dtype":"float32","values":["0.5","1.25"]}]
```

```sh
python -S -B empty_batch_loss_receipt.py plan.json observed.json \
  --require-plan-sha256 <independently-approved-plan-digest>
```

Exit 0 = matching complete roster and valid evidence; 1 = missing,
unavailable, unexpected, wrong shape/type/count; 2 = invalid evidence.
Finite decimal strings preserve literal numerical evidence with exact
rational aggregation. The actual replay maps binary32 values into their
exact decimal expansions before checking. It does not verify that
arbitrary supplied values came from an honest inference engine, inspect
training labels, apply class weights/ignore masks, or infer a production
loss definition. For weighted or masked losses, a different explicitly
approved denominator is needed.

Reproduce with no weights or model service:

```sh
python -m pip install onnx==1.24.0 onnxruntime==1.31.1 numpy==2.3.5
python -B empty_batch_loss_replay.py
python -S -B -m unittest test_empty_batch_loss_receipt -v
```

[Recorded native evidence](empty-batch-loss-observed.json).
