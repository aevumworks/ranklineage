# Attention: equivalent Boolean mask shapes can change results

[ONNX issue #9160](https://github.com/onnx/onnx/issues/9160) describes
causal Attention reference failures on broadcast masks. We independently
exercise 36 checker-valid small ONNX opset-25 graphs, using two query
lengths, three Boolean key patterns and six mask shapes. Full masks
also include per-query differences. The zero-logit, single-head,
uncached oracle intersects the literal Boolean mask with the top-left
causal triangle; uniform allowed-value means are exact rational numbers.
An all-masked row has zero output in this explicit fixture policy.

ONNX 1.24.0 reference: 15 exact, 15 different, six unavailable.
ONNX Runtime 1.31.0 CPU: 12 exact, 24 unavailable. An unavailable
engine output is not counted as a wrong tensor or a success.
Materializing the Boolean broadcast into an explicit query-by-key
matrix preserves each row and gives 36/36 exact results in **both**
engines. These are 144 actual synthetic executions, with graph
optimization disabled; no trained weights or hosted inference.

```python
from causal_mask_receipt import expand, causal_allowed, uniform_values
p = {"queries":2,"keys":4,"shape":[4],"values":[False,True,True,True]}
assert expand(p)=={"shape":[2,4],"values":[False,True,True,True]*2}
assert causal_allowed(p)==[[],[1]]
assert uniform_values(p,[0,1,2,3])==[[0,1],[1,1]]
```

If the caller independently knows the zero-cache single-head mask and
wants to verify an explicitly materialized candidate, compare exact
Boolean entries with that pinned plan:

```sh
python -S -B causal_mask_receipt.py plan.json observed.json --plan-sha256 APPROVED_SHA256
```

Observed shape must be [query count,key count] with flat Boolean values
in row-major order. Exit 0 matches, 1 differs, 2 evidence unavailable.
No files written, and no general attention model is evaluated by the
checker. It does not infer cache offsets, support arbitrary batch/head
axes, handle additive masks, or prove arbitrary nonzero-logit model
correctness. Only the stated shape subset is admitted.

Native replay: install `onnx==1.24.0 onnxruntime==1.31.0 numpy==2.6.0`
and run `python causal_mask_replay.py`. For a separate denominator
boundary check, see [AveragePool receipt](AVERAGE-POOL-RECEIPT.md).

For exact captured output verification, including the uniform-value CLI mode,
see [operator receipts demo](OPERATOR-RECEIPTS-DEMO.md).
