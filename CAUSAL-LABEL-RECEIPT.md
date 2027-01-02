# Causal-model label supervision is a position contract

When EOS and PAD deliberately share a token ID, masking every matching ID
can remove labels for actual sequence end tokens, not just padding.
[Transformers #52542](https://github.com/huggingface/transformers/issues/52542)
describes this behavior. Ordinary causal labels should reproduce the
attended pre-tokenized sequence and ignore only inserted padding positions
under this explicit supervision policy.

We independently authored two sets of three ragged integer token rows,
using a six-item synthetic WordLevel tokenizer (no model or vocabulary
download). Actual Transformers 5.26.0/5.27.1, tokenizers 0.23.3, NumPy 2.6.0:
two pad-ID policies × left/right padding × dynamic extent or multiple of
8 × two sequence sets = 16 native calls per release. Per release, 12
native calls differ from the independent position-based expected labels:
32 attended EOS positions and 8 other explicitly attended PAD positions
are masked (40 total). Distinct-ID ordinary EOS controls are correct.
The explicit-position adapter preserves every active ID and ignores every
inserted padding position in all 32 calls. This does not measure
training loss or actual model behavior.

The receipt checks all three unshifted integer matrices independently:
input IDs, attention mask and labels. It counts ignored active labels,
ignored EOS, incorrectly supervised padding and all per-array deviations.
Original token rows, padding ID, EOS ID, padding side and optional
padding multiple are approved before the collator runs. The Python
reference does not import a tokenizer or compute expected labels from the
candidate's mask.

```sh
python -S -B causal_label_receipt.py causal-label-demo/approved.json --require-plan-sha256 95f219abcd1a41052ca0e5a6da139995989377c4ad08a8c2cae9c2ee89ab5b81 --observed causal-label-demo/native.json
python -S -B causal_label_receipt.py causal-label-demo/approved.json --require-plan-sha256 95f219abcd1a41052ca0e5a6da139995989377c4ad08a8c2cae9c2ee89ab5b81 --observed causal-label-demo/explicit.json
```

These are actual saved native and repaired output matrices. First exits
1, second exits 0. Exit 2 denotes unavailable evidence. Omit observed
to generate the explicit reference batch using just Python.

For actual tokenizer integration, the companion adapter invokes public
tokenizer.pad, verifies the padded IDs and mask against the independently
computed contract, and then makes int64 labels using the approved
position mask:

```python
from causal_label_receipt import collate
batch = collate(tokenizer, plan)
```

Scope: ordinary nonpacked causal LM, all provided sequence tokens are
explicitly supervised, dynamic padding, no truncation, model-specific
target shifting, assistant-only or custom label masks. Do not use this
adapter for an SFT objective that intentionally excludes prompt tokens.
The receipt never reads model weights, accesses a model API or trains.
Bounded nonnegative token IDs, nonempty rows, fixed ignore index -100.

```sh
python -m pip install transformers==5.27.1 tokenizers==0.23.3 numpy==2.6.0
python -B causal_label_native.py
python -S -B -m unittest test_causal_label_receipt
```

## Explicit supervised spans are a different objective

Fixing PAD/EOS aliasing alone does not make an ordinary causal collator
suitable for supervised fine-tuning with prompt exclusion. A separate
span contract supplies ordered, disjoint half-open token intervals for
each original unpadded row. The caller, not the tokenizer or model,
authorizes these intervals. The adapter maps them through verified
native padding and assigns the original ID only to authorized target
positions. It does not infer assistant roles or delimiters from token ID
equality. Every allowed target must have an active predecessor in its
original row (index at least one); this reflects the usual next-token
shift contract and refuses first-position supervision rather than
pretending that position supplies a valid target. Empty supervision in
one row is allowed when the whole batch contains some targets.

We used the same two actual Transformers releases, two explicit span
rosters, pad alias versus distinct, left/right padding, width dynamic
or multiple of 8: 16 batches per version, 32 total. Each case compares
the native ordinary collator, the all-active position repair above,
and the explicit span adapter. Across both releases:

| Label policy | Missing supervised positions | Lost supervised EOS | Unintended active prompt labels |
| --- | ---: | ---: | ---: |
| Native ordinary collator | 88 | 72 | 144 |
| All-active position repair | 0 | 0 | 192 |
| Explicit supervised spans | 0 | 0 | 0 |

All 224 authorized target positions match the exact source IDs with
the explicit span adapter; all ignored positions and input/mask
matrices also match. The naive all-active repair fixes missing
EOS but would supervise unwanted prompt tokens. These are intentional
comparisons of different objectives, not a new defect in ordinary
collation or evidence of actual model performance.

```sh
python -S -B supervised_span_receipt.py supervised-span-demo/approved.json --require-plan-sha256 fde60fd24cc8224b560c9186497ec20458c5609a4d70d74dda7ae834f2e13569 --observed supervised-span-demo/native.json
python -S -B supervised_span_receipt.py supervised-span-demo/approved.json --require-plan-sha256 fde60fd24cc8224b560c9186497ec20458c5609a4d70d74dda7ae834f2e13569 --observed supervised-span-demo/all-active.json
python -S -B supervised_span_receipt.py supervised-span-demo/approved.json --require-plan-sha256 fde60fd24cc8224b560c9186497ec20458c5609a4d70d74dda7ae834f2e13569 --observed supervised-span-demo/explicit.json
```

The first two actual captures intentionally fail, the third passes.
Omit observed to construct the explicit standard-library reference.
For real tokenizer integration:

```python
from supervised_span_receipt import collate
batch = collate(tokenizer, plan)
```

Plan schema is a batch as specified above plus supervised_spans (one
list of intervals per row). No packed sequences, chat-template
inference, truncation, custom loss weights or model-specific shifting.
The count is a token-label contract, not a measured gradient or loss.
No model/API/weights used.

```sh
python -B supervised_span_native.py
python -S -B -m unittest test_supervised_span_receipt
```
