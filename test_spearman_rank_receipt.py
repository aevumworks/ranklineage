import json
from decimal import Decimal
from pathlib import Path
import random
import unittest
from spearman_rank_receipt import check,midrank2,terms,coefficient

class SpearmanRankTest(unittest.TestCase):
    def test_independent_quadratic_rank_oracle(self):
        rng=random.Random(314)
        for _ in range(200):
            x=[2**60+rng.randrange(-8,9) for _ in range(rng.randrange(2,40))]
            y=[Decimal(rng.randrange(-8,9))/2 for _ in x]
            def oracle(z):return [2*sum(w<v for w in z)+sum(w==v for w in z)+1 for v in z]
            self.assertEqual(midrank2(x),oracle(x))
            self.assertEqual(midrank2(y),oracle(y))
            a=[v-len(x)-1 for v in oracle(x)];b=[v-len(x)-1 for v in oracle(y)]
            self.assertEqual(terms(x,y),(sum(i*j for i,j in zip(a,b)),sum(i*i for i in a),sum(j*j for j in b)))
    def test_precision_and_undefined(self):
        x=[2**60+i for i in range(8)]; y=[1,2,3,4,6,5,8,7]
        self.assertTrue(check(x,y,Decimal("0.9523809523809524"))["accepted"])
        self.assertFalse(check(x,y,None)["accepted"])
        self.assertTrue(check([1,1],[0,1],None)["accepted"])
        self.assertFalse(check([1,1],[0,1],1)["accepted"])
        for v in (True,Decimal("NaN"),1.0):
            with self.assertRaises(ValueError):terms([v,1],[0,1])
    def test_recorded_versions(self):
        for version in ("117","118"):
            rows=json.loads((Path(__file__).resolve().parent/f"spearman-rank-{version}-observed.json").read_text())["cases"]
            self.assertEqual(len(rows),40)
            for fn in ("spearmanr","spearmanrho"):
                self.assertEqual(sum(not r["result"][fn]["raw"]["accepted"] for r in rows),12)
                self.assertTrue(all(r["result"][fn]["typed_rank_control"]["accepted"] for r in rows))
