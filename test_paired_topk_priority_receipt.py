import importlib.util
import itertools
import json
from fractions import Fraction
from pathlib import Path
import random
import unittest

from class_probability_receipt import table
from paired_topk_priority_receipt import assess

ROOT=Path(__file__).resolve().parent


class PairedTopKPriorityTests(unittest.TestCase):
    def test_identical_predictions_independent_extrema_are_not_shared(self):
        a={"classes":["a","b"],"rows":[{"id":"x","probabilities":["1/2","1/2"]}]}
        r=assess(a,a,{"x":"a"},1)
        self.assertEqual((r["shared_min_b_minus_a"],r["shared_max_b_minus_a"]),(0,0))
        self.assertEqual((r["separate_priority_loose_min"],r["separate_priority_loose_max"]),(-1,1))
        self.assertFalse(r["strict_ranking_reversal_possible"])

    def test_exhaustive_shared_permutations_and_reordered_score_columns(self):
        rng=random.Random(71)
        for n in (3,4,5):
            classes=[str(i) for i in range(n)]
            for case in range(10):
                truth={str(i):rng.choice(classes) for i in range(7)}
                def doc(labels):
                    rows=[]
                    for ident in truth:
                        w=[rng.randrange(1,5) for _ in range(n)]
                        rows.append({"id":ident,"probabilities":[str(Fraction(x,sum(w))) for x in w]})
                    return {"classes":labels,"rows":rows}
                a=doc(classes);b=doc(classes[::-1])
                _,ra=table(a);_,rb=table(b)
                for k in range(1,n):
                    result=assess(a,b,truth,k)
                    def diff(order):
                        index={c:i for i,c in enumerate(order)}
                        def hits(rows):
                            return sum(truth[i] in sorted(v,key=lambda c:(-v[c],index[c]))[:k] for i,v in rows.items())
                        return hits(rb)-hits(ra)
                    values=[diff(p) for p in itertools.permutations(classes)]
                    lo,hi=min(values),max(values)
                    self.assertEqual((result["shared_min_b_minus_a"],result["shared_max_b_minus_a"]),(lo,hi))
                    self.assertEqual(diff(result["min_witness"]["priority_highest_first"]),lo)
                    self.assertEqual(diff(result["max_witness"]["priority_highest_first"]),hi)
                    self.assertEqual(result["strict_ranking_reversal_possible"],lo<0<hi)

    def test_invalid_roster(self):
        a={"classes":["a","b"],"rows":[{"id":"x","probabilities":["1/2","1/2"]}]}
        b={"classes":["a","c"],"rows":[{"id":"x","probabilities":["1/2","1/2"]}]}
        with self.assertRaises(ValueError):assess(a,b,{"x":"a"},1)
        with self.assertRaises(ValueError):assess(a,a,{"y":"a"},1)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"),"native sklearn optional")
    def test_native_fixed_grid_shared_witnesses(self):
        from digits_paired_topk_replay import replay
        self.assertEqual(replay(),json.loads((ROOT/"digits-paired-topk-observed.json").read_text()))
