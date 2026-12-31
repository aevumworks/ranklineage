import itertools
import json
import unittest
from fractions import Fraction
from pathlib import Path
from labeled_covariance_receipt import calculate,review
class CovTest(unittest.TestCase):
    def test_label_intersection(self):
        plan={"x":[["A",4],["B",6],["C",8]],"y":[["B",4],["A",1],["C",8]],"weights":[["B",1],["A",1]],"ddof":1}
        self.assertEqual(calculate(plan),(["A","B"],Fraction(3)))
        self.assertFalse(review(plan,2.25)["match"])
        self.assertTrue(review(plan,3)["match"])
    def test_explicit_two_pass_reference(self):
        for xs,ys,ws in itertools.product(itertools.product((-1,0,2),repeat=2),itertools.product((-1,0,2),repeat=2),itertools.product((1,2,3),repeat=2)):
            for d in (0,1):
                plan={"x":[["a",xs[0]],["b",xs[1]],["c",9]],"y":[["b",ys[1]],["a",ys[0]]],"weights":[["b",ws[1]],["a",ws[0]]],"ddof":d}
                n=2;s=sum(ws)
                mx=sum(Fraction(x*w,s) for x,w in zip(xs,ws));my=sum(Fraction(y*w,s) for y,w in zip(ys,ws))
                want=sum(Fraction(w,s)*(x-mx)*(y-my) for x,y,w in zip(xs,ys,ws))*Fraction(n,n-d)
                self.assertEqual(calculate(plan)[1],want)
    def test_invalid(self):
        p={"x":[["a",1]],"y":[["a",2]],"weights":[["a",1]],"ddof":1}
        with self.assertRaises(ValueError):calculate(p)
        p["ddof"]=0;p["weights"]=[["a",0]]
        with self.assertRaises(ValueError):calculate(p)
        p["weights"]=[["a",1],["a",1]]
        with self.assertRaises(ValueError):calculate(p)
    def test_captured(self):
        r=json.loads((Path(__file__).resolve().parent/"labeled-covariance-observed.json").read_text())
        self.assertEqual(sum(x["calls"] for x in r["counts"]),72)
        self.assertEqual([x["mismatches"] for x in r["counts"]],[0,12,0,0])
