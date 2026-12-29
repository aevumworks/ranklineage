# Try real ONNX inference receipts without installing ONNX

From an extracted current source ZIP, run:

```sh
python -S -B try_operator_receipts.py
```

Four small checker-valid graphs were executed with ONNX 1.24.0
ReferenceEvaluator and ONNX Runtime 1.31.0 CPU. The captured source
fixture is SHA-256 pinned and can be independently regenerated with
`python -B capture_operator_demo.py`. There are no model weights, API
calls, or service credentials. The no-install demo replays the actual
receipt commands from an isolated temporary directory; it does not
execute ONNX itself.

| Actual graph | Reference | CPU |
|---|---|---|
| AveragePool ceil-only partial window | Different | Matched |
| AveragePool declared pad | Matched | Matched |
| Attention broadcast Boolean mask | Different | Unavailable |
| Attention explicit Boolean mask | Matched | Matched |

All seven available observed vectors go through the existing exact CLI
receipts; the one unavailable engine result remains unavailable. No
output is invented, rounded, or silently treated as passing.
For Attention the observed shape and exact rational values are checked
under the deliberately limited zero-logit single-head uncached oracle.
For pooling the fixture shape must match and the rational vector
receipt distinguishes declared pad from ceil-only extension.

To replay against your independently approved uniform value plan:

```sh
python -S -B causal_mask_receipt.py plan.json observed.json --uniform-output --plan-sha256 APPROVED_SHA256
```

Plan: `{"mask":{"queries":2,"keys":4,"shape":[4],"values":[false,true,true,true]},"value_vector":[0,6,12,18]}`.
Observed: `{"shape":[1,1,2,1],"values":[[0,1],[6,1]]}`.
These are exact rational pairs and an explicitly supported shape, not
a general proof of attention correctness.

See [AveragePool](AVERAGE-POOL-RECEIPT.md) and
[Causal mask](CAUSAL-MASK-RECEIPT.md) for the larger native trials.
The capture contains no private inputs and execution reuses no user data.
