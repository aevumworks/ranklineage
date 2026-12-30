# Identical predictions, different IoU winners

A multilabel evaluation may rank the same submitted predictions differently
depending on whether all intersections/unions are pooled, each sample gets
equal weight, or both-empty samples are counted as perfect rather than zero.
The [scikit-learn Jaccard API](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.jaccard_score.html)
exposes these as distinct scoring choices. None is intrinsically a defect.

Actual scikit-learn 1.8.0 / NumPy 2.3.5 ran all 512 possible binary
predictions for an invented three-sample, three-label truth under four
policies, plus four all-empty controls. All 2,052 native calls agreed
with independent exact set arithmetic (absolute tolerance 1e-12).
64 of the 512 predictions had a both-empty row.

The same two fictional candidates yield:

| Policy | A | B | Winner |
|---|---:|---:|---|
| Pooled IoU, empty=0 | 1/5 | 1/2 | B |
| Mean per sample, empty=0 | 1/3 | 2/9 | A |
| Mean per sample, empty=1 | 1/3 | 5/9 | B |

A correctly predicts one small sample; B predicts two labels of a
three-label sample and correctly predicts the empty sample. Neither
model changes across the three comparisons. No model inference,
real benchmark score or security conclusion is involved.

## Verify your own multilabel roster

Independently approve and retain the SHA-256 of the plan, including
the exact model IDs, sample IDs, class names, truth and selected policy.
Submit a separate prediction list using the same logical IDs. Use
empty lists for observed empty label sets; missing rows are not empty
predictions. Example files can be generated from the included fictional
fixture without importing NumPy or sklearn, in a fresh directory:

```sh
python -S -B -c "import json; from pathlib import Path; from jaccard_roster_replay import example; p,o=example(); open('jaccard-plan.json','x',encoding='utf8').write(json.dumps(p)); open('jaccard-predictions.json','x',encoding='utf8').write(json.dumps(o))"
python -S -B -c "import hashlib; from pathlib import Path; print(hashlib.sha256(Path('jaccard-plan.json').read_bytes()).hexdigest())"
python -S -B jaccard_roster_receipt.py jaccard-plan.json jaccard-predictions.json --require-plan-sha256 APPROVED_DIGEST
```

The fixture command writes only those two named example files; use new
paths or a clean source directory. The receiver itself is read-only and
returns exact rational scores and winner sets, including ties. It
reports alternative policy winners separately without changing the
selected policy. Exit 0 = complete scored roster; 1 = missing/extra
model or sample (no winners); 2 = malformed, unsupported or wrong pin.
Duplicate labels/IDs and unknown labels are rejected. Rows can reorder
because the join is explicitly keyed.

Scope: unweighted multilabel sets, at most 32 models, 4,096 sample IDs,
256 label names, 4 MiB per JSON file. Does not audit mask geometry,
label extraction, exclusions, weighting, confidence thresholds, or
actual model inference.

Native replay:

```sh
python -m pip install scikit-learn==1.8.0 numpy==2.3.5
python -B jaccard_roster_replay.py
python -S -B -m unittest test_jaccard_roster_receipt -v
```

[Captured native evidence](jaccard-roster-observed.json).
