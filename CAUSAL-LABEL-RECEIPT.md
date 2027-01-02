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
