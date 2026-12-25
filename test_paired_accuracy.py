from collections import Counter
import itertools
import json
from pathlib import Path
import unittest
from paired_accuracy import assess

ROOT=Path(__file__).resolve().parent


class PairedAccuracyTests(unittest.TestCase):
    def test_all_small_ordered_resamples(self):
        # Independent ordered enumeration of labelled test rows, not coefficient DP.
        for n in range(1,6):
            for a,b,z in itertools.product(range(n+1),repeat=3):
                if a+b+z!=n:continue
                labels=[1]*a+[-1]*b+[0]*z
                brute=Counter()
                for sample in itertools.product(labels,repeat=n):
                    d=sum(sample)
                    brute["a_ahead" if d>0 else "b_ahead" if d<0 else "tie"]+=1
                got=assess(z,a,b,0)
                self.assertEqual({k:int(v) for k,v in got["outcome_counts"].items()},
                                 {k:brute[k] for k in ("a_ahead","b_ahead","tie")})

    def test_frozen_native_joint_counts_and_prediction_identity(self):
        frozen=json.loads((ROOT/"digits-paired-observed.json").read_text())
        prior=json.loads((ROOT/"digits-weight-observed.json").read_text())
        self.assertEqual(frozen["test_index_sha256"],prior["test_index_sha256"])
        self.assertEqual(frozen["prediction_sha256"],[prior["prediction_sha256"][m] for m in frozen["models"]])
        cases=[frozen["observed"],*frozen["counterfactual_same_marginals"]]
        for c in cases:
            self.assertEqual(c,assess(**c["joint_counts"]))
            self.assertEqual((c["a_correct"],c["b_correct"]),(533,530))
            self.assertEqual(sum(int(v) for v in c["outcome_counts"].values()),540**540)
        self.assertEqual([c["empirical_percent"]["b_ahead"] for c in cases],[11.713391,0.0,19.655696])

    def test_invalid_counts(self):
        for c in [(0,0,0,0),(-1,2,3,4),(True,0,0,0),(1001,0,0,0),(1.5,0,0,0)]:
            with self.assertRaises(ValueError):assess(*c)
