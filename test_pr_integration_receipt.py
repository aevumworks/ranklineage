from fractions import Fraction
from itertools import product
import unittest

from pr_integration_receipt import metrics,assess


class PRIntegrationTests(unittest.TestCase):
    def test_exact_ties_and_reference_threshold_oracle(self):
        # A threshold scan independent of the grouping implementation.
        count=0
        for truth in product((False,True),repeat=4):
            if sum(truth) in (0,4):continue
            for score in product((0,1,2),repeat=4):
                points=[(Fraction(0),Fraction(1))]
                for threshold in sorted(set(score),reverse=True):
                    chosen=[t for t,s in zip(truth,score) if s>=threshold]
                    points.append((Fraction(sum(chosen),sum(truth)),Fraction(sum(chosen),len(chosen))))
                ap=sum((r1-r0)*p1 for (r0,p0),(r1,p1) in zip(points,points[1:]))
                trap=sum((r1-r0)*(p0+p1)/2 for (r0,p0),(r1,p1) in zip(points,points[1:]))
                self.assertEqual(metrics(truth,score),(ap,trap))
                count+=1
        self.assertEqual(count,1134)

    def test_explicit_roster_and_reversal(self):
        # Model A ties all items, model B ranks a negative first then positive.
        rows=[{"id":"x","truth":True,"a":0,"b":1},
              {"id":"y","truth":False,"a":0,"b":2},
              {"id":"z","truth":False,"a":0,"b":0}]
        report=assess(rows)
        self.assertEqual(report["a_ap"],"1/3")
        self.assertEqual(report["a_trapezoid"],"2/3")
        self.assertEqual(report["b_ap"],"1/2")
        self.assertEqual(report["b_trapezoid"],"1/4")
        self.assertTrue(report["strict_reversal"])
        with self.assertRaises(ValueError):assess([rows[0],rows[0]])
        with self.assertRaises(ValueError):metrics([True,True],[1,2])

    def test_recorded_native_metrics_and_pair_orders(self):
        import json
        from pathlib import Path
        from pr_integration_receipt import order
        report=json.loads(Path(__file__).with_name("digits-pr-integration-observed.json").read_bytes())
        self.assertEqual(report["conditions"],50)
        self.assertEqual(report["pair_comparisons"],100)
        self.assertEqual(report["roster"],540)
        by={}
        for r in report["cases"]:
            ap,trap=Fraction(r["ap"]),Fraction(r["trapezoid"])
            self.assertAlmostEqual(float(ap),r["sklearn_ap"],places=12)
            self.assertAlmostEqual(float(trap),r["sklearn_trapezoid"],places=12)
            by.setdefault(r["digit"],{})[r["k"]]=(ap,trap)
        from itertools import combinations
        flips=[]
        for c,v in sorted(by.items()):
            for a,b in combinations(sorted(v),2):
                oa,ot=order(v[a][0],v[b][0]),order(v[a][1],v[b][1])
                if {oa,ot}=={"a","b"}:
                    flips.append({"digit":c,"a_k":a,"b_k":b,"ap_winner":a if oa=="a" else b,
                                  "trapezoid_winner":a if ot=="a" else b})
        self.assertEqual(flips,report["strict_reversals"])
        self.assertEqual(len(flips),5)
        self.assertEqual([r for r in report["top_sets"] if r["ap"]!=r["trapezoid"]],
                         [{"digit":5,"ap":[1,3,5,11],"trapezoid":[1]}])
