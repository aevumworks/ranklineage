# Empty segmentation masks can reverse a ranking

[MLE-Bench issue #183](https://github.com/openai/mle-bench/issues/183)
reports the constant-empty prediction histogram bug, and
[existing PR #184](https://github.com/openai/mle-bench/pull/184) adds the missing
empty-prediction condition. This independent replay assesses that existing
candidate, rather than creating another patch.

The original and candidate source files are fetched by exact commits and
SHA-256 checked before extracting the real `iou_metric` function AST.
Only that function is executed using NumPy 2.3.5, not the full benchmark,
a trained model, or any Kaggle data. The reference computes the count of
strict thresholds satisfied in integer arithmetic:
`20 * intersection > k * union` for `k = 10..19`, with 10/10 for two empty
masks. These are ten equally weighted thresholds, not ordinary raw IoU.

| Invented fixture panel | Cases | Original incorrect | Candidate incorrect |
| --- | ---: | ---: | ---: |
| Every 2×2 truth/prediction pair | 256 | 5 | 0 |
| Every 3×3 contingency-count class | 220 | 5 | 0 |
| Native 101×101 empty predictions, varied truth area | 102 | 50 | 0 |
| Native 101×101 threshold boundary controls | 30 | 0 | 0 |
| **Total** | **608** | **60** | **0** |

For the 3×3 contingency classes, each truth area has the same canonical
foreground placement and all combinations of TP, FP, FN and TN compatible
with that area. Among 1,099 pairs with different reference scores within the
same truth area, the original reverses 18 strict comparisons and replaces
nine strict comparisons with ties. The candidate has zero such reversals
or ties. These comparisons are contingency classes, not 1,099 independent
trained model comparisons.

Example: with six foreground pixels in a nine-pixel reference, an empty
prediction scores 0.4 under the old grader. A partial prediction with
TP=4, FP=1, FN=2, TN=2 scores 0.2. The first is wrongly ranked higher;
the independent reference and candidate score them 0 and 0.2 respectively.
Even a no-object prediction can appear superior to a genuine partial match.

## Repeat

Download these two exact source files, not moving branches:

- [Original grade.py](https://raw.githubusercontent.com/openai/mle-bench/3f3a50b15ed3a7362562dd3153bae373dde8f4d5/mlebench/competitions/tgs-salt-identification-challenge/grade.py), SHA-256 `3e4ca332f8c61281ebc3457c7fb5503401e32e9a103fed7c4baeb0467bc44b44`
- [PR #184 grade.py](https://raw.githubusercontent.com/alibb007/mle-bench/43ff59fc570ab4e63a8021dc37edc39f55a61a11/mlebench/competitions/tgs-salt-identification-challenge/grade.py), SHA-256 `adc1c5fd5c6584e61587aa652820be5ed6f1aec94d765dc2cb3dafdcf675be83`

With NumPy 2.3.5 installed, save as `salt-base.py` and `salt-pr184.py`:

```sh
python -B salt_mask_replay.py salt-base.py salt-pr184.py
```

Compare the JSON with [salt-mask-observed.json](salt-mask-observed.json).
This tests the pinned candidate across bounded binary mask fixtures and
strict threshold edges, not malformed submissions, RLE decoding, a
natural dataset's prevalence, or benchmark leaderboard changes.
