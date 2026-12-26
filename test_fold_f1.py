import json
from fractions import Fraction
from pathlib import Path
import unittest

from fold_f1 import assess

ROOT = Path(__file__).resolve().parent


class FoldF1Test(unittest.TestCase):
    def test_equal_size_equal_positive_support_can_reverse(self):
        folds = [
            {"id": "1", "positive": 1, "negative": 2,
             "models": {"A": {"tp": 0, "fp": 0}, "B": {"tp": 1, "fp": 1}}},
            {"id": "2", "positive": 1, "negative": 2,
             "models": {"A": {"tp": 1, "fp": 0}, "B": {"tp": 1, "fp": 2}}},
        ]
        r = assess(folds)
        self.assertEqual(r["pooled"], {"A": "2/3", "B": "4/7"})
        self.assertEqual(r["equal_fold"], {"A": "1/2", "B": "7/12"})
        self.assertEqual(r["pooled_winners"], ["A"])
        self.assertEqual(r["equal_fold_winners"], ["B"])
        self.assertEqual(r["reversals"], [["A", "B"]])
        with self.assertRaises(ValueError):
            assess([folds[0], folds[0]])
        folds[1]["models"]["A"]["tp"] = 2
        with self.assertRaises(ValueError):
            assess(folds)

    def test_undefined_binary_f1_explicit_zero_and_missing_roster(self):
        row = {"id": "a", "positive": 0, "negative": 1,
               "models": {"A": {"tp": 0, "fp": 0}}}
        self.assertEqual(assess([row])["pooled"], {"A": "0"})
        other = dict(row, id="b", models={"B": {"tp": 0, "fp": 0}})
        with self.assertRaises(ValueError):
            assess([row, other])
        row["models"]["A"]["tp"] = False
        with self.assertRaises(ValueError):
            assess([row])

    def test_frozen_real_observations(self):
        observed = json.loads((ROOT/"digits-fold-f1-observed.json").read_text())
        old = json.loads((ROOT/"digits-weight-observed.json").read_text())
        self.assertEqual(observed["prediction_sha256"], old["prediction_sha256"])
        self.assertEqual(observed["test_index_sha256"], old["test_index_sha256"])
        cases = observed["cases"]
        self.assertEqual([(c["folds"], c["digit"]) for c in cases],
                         [(k, d) for k in (5, 10, 20) for d in range(10)])
        self.assertEqual(sum(c["eligible_pairs"] for c in cases), 630)
        flips = []
        for c in cases:
            a, b = ({k: Fraction(v) for k, v in c[field].items()}
                    for field in ("pooled", "equal_fold"))
            for x in sorted(a):
                for y in sorted(a):
                    if x < y and (a[x]-a[y])*(b[x]-b[y]) < 0:
                        flips.append((c["folds"], c["digit"], x, y))
            self.assertEqual(c["pooled_winners"], c["equal_fold_winners"])
        self.assertEqual(flips, [(20, 9, "centroid", "gaussian_nb")])
