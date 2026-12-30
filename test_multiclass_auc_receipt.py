import json
from fractions import Fraction
from pathlib import Path
import unittest
from multiclass_auc_receipt import aggregate,review

class MulticlassAucTests(unittest.TestCase):
    def test_directed_counts_and_aggregation(self):
        support=[1,1,8]
        rows=[(0,1,2),(0,2,0),(1,0,2),(1,2,16),(2,0,16),(2,1,16)]
        result=aggregate(support,rows)
        self.assertEqual(Fraction(result["ovr"]),Fraction(19,27))
        self.assertEqual(Fraction(result["ovo"]),Fraction(5,6))
        self.assertTrue(review(support,rows,"ovr","19/27")["matched"])
        self.assertFalse(review(support,rows,"ovr","5/6")["matched"])
        self.assertEqual(aggregate(support,rows[::-1]),result)
        for r in (rows[:-1],rows+[rows[0]],rows[:-1]+[(2,1,17)],rows[:-1]+[(2,2,0)]):
            with self.assertRaises(ValueError):aggregate(support,r)
        with self.assertRaises(ValueError):review(support,rows,"macro","19/27")
        with self.assertRaises(ValueError):aggregate([1,0,8],rows)

    def test_balanced_and_recorded_evidence(self):
        from itertools import product
        for values in product(range(3),repeat=6):
            pairs=[(i,j) for i in range(3) for j in range(3) if i!=j]
            rows=[(i,j,v) for (i,j),v in zip(pairs,values)]
            self.assertTrue(aggregate([1,1,1],rows)["equal"])
        data=json.loads(Path(__file__).with_name("digits-multiclass-auc-observed.json").read_text())
        self.assertEqual(len(data["cases"]),44)
        self.assertEqual(data["different"],27)
        for r in data["cases"]:
            diff=Fraction(r["ovr"])-Fraction(r["ovo"])
            self.assertEqual(diff,Fraction(r["difference"]))
            self.assertEqual(not diff,r["equal"])
        self.assertEqual(sum(not r["equal"] for r in data["cases"]),27)
        self.assertTrue(all(r["equal"] for r in data["cases"] if r["focus"] is None))

if __name__=="__main__":unittest.main()
