import json
import unittest
from fractions import Fraction
from pathlib import Path
from rolling_variance_receipt import expected,review

class RollingVarianceTest(unittest.TestCase):
    def test_missing(self):
        self.assertEqual(expected([1,None,3,5,7],3,1,1),[None,None,Fraction(2),Fraction(2),Fraction(4)])
    def test_reference(self):
        from itertools import product
        for values in product((None,-2,0,1),repeat=4):
            for win,d in product((1,2,3),(0,1)):
                exact=[]
                for i in range(4):
                    v=[Fraction(x) for x in values[max(0,i-win+1):i+1] if x is not None]
                    exact.append(sum((x-sum(v)/len(v))**2 for x in v)/(len(v)-d) if len(v)>d else None)
                self.assertEqual(expected(list(values),win,1,d),exact)
    def test_observed(self):
        plan={"values":[1,2,3],"window":3,"min_periods":3,"ddof":1}
        self.assertTrue(review(plan,[None,None,1.0])["match"])
        self.assertEqual(review(plan,[None,None,2/3])["differences"][0]["index"],2)
        with self.assertRaises(ValueError):review(plan,[1])
    def test_captured(self):
        r=json.loads((Path(__file__).resolve().parent/"rolling-variance-observed.json").read_text())
        self.assertEqual(sum(x["calls"] for x in r["counts"]),144)
        self.assertEqual([x["mismatches"] for x in r["counts"]],[0,0,0,0,19,20])
