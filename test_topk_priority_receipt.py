import importlib.util
import itertools
import json
import random
from fractions import Fraction
from pathlib import Path
import unittest

from class_probability_receipt import table
from topk_priority_receipt import assess

ROOT=Path(__file__).resolve().parent


class TopKPriorityTests(unittest.TestCase):
    def test_shared_priority_is_tighter_than_independent_rows(self):
        classes=["a","b","c"]
        doc={"classes":classes,"rows":[{"id":c,"probabilities":["1/3"]*3} for c in classes]}
        result=assess(doc,{c:c for c in classes},1)
        self.assertEqual((result["certain_hits"],result["possible_hits_rowwise"]),(0,3))
        self.assertEqual((result["shared_priority_min_hits"],result["shared_priority_max_hits"]),(1,1))

    def test_exhaustive_independent_permutations(self):
        rng=random.Random(117)
        for n in (3,4,5):
            classes=[str(i) for i in range(n)]
            for case in range(15):
                rows=[];truth={}
                for i in range(9):
                    weights=[rng.randrange(1,4) for _ in classes]
                    rows.append({"id":str(i),"probabilities":[str(Fraction(v,sum(weights))) for v in weights]})
                    truth[str(i)]=rng.choice(classes)
                doc={"classes":classes,"rows":rows}
                _,scores=table(doc)
                for k in range(1,n):
                    r=assess(doc,truth,k)
                    def hits(priority):
                        order={c:i for i,c in enumerate(priority)}
                        return sum(truth[ident] in sorted(values,key=lambda c:(-values[c],order[c]))[:k]
                                   for ident,values in scores.items())
                    totals=[hits(p) for p in itertools.permutations(classes)]
                    self.assertEqual((r["shared_priority_min_hits"],r["shared_priority_max_hits"]),(min(totals),max(totals)))
                    self.assertEqual(hits(r["min_priority_highest_first"]),min(totals))
                    self.assertEqual(hits(r["max_priority_highest_first"]),max(totals))

    def test_invalid_roster_and_k(self):
        doc={"classes":["a","b"],"rows":[{"id":"1","probabilities":["1/2","1/2"]}]}
        for truth,k in (({},1),({"1":"x"},1),({"1":"a"},2),({"1":"a"},True)):
            with self.assertRaises(ValueError):assess(doc,truth,k)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"),"native sklearn optional")
    def test_native_digits_priority_witnesses(self):
        from digits_topk_priority_replay import replay
        self.assertEqual(replay(),json.loads((ROOT/"digits-topk-priority-observed.json").read_text()))
