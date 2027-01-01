import hashlib
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from fractions import Fraction
from citation_horizon_batch import expected, review, KEYS
from citation_window_receipt import reference


def controls():
    rng=random.Random(81)
    for case in range(40):
        times={str(i):rng.randrange(2010,2031) for i in range(25)}
        times["focal"]=2020
        edges=[[a,b] for a in times for b in times if a!=b and rng.random()<0.06]
        queries=[{"id":str(i),"cutoff":rng.randrange(2020,2036),
                  "include_same_time":bool(i%2)} for i in range(20)]
        yield {"times":times,"edges":edges,"focal":"focal","queries":queries}


def observations(plan):
    out=[]
    for q in plan["queries"]:
        ref,_=reference({"times":plan["times"],"edges":plan["edges"],"focal":plan["focal"],
                         "cutoff":q["cutoff"],"include_same_time":q["include_same_time"]})
        out.append({"id":q["id"],**{k:len(ref["categories"][k]) for k in KEYS},
                    "exact":ref["exact"]})
    return out


class HorizonTests(unittest.TestCase):
    def test_exact_single_window_parity(self):
        for plan in controls():
            self.assertEqual(expected(plan),observations(plan))
    def test_same_score_different_categories(self):
        p={"times":{"p":2019,"f":2020,"a":2020,"b":2021,"c":2022},
           "edges":[["f","p"],["a","p"],["b","p"],["c","p"]],
           "focal":"f","queries":[{"id":"early","cutoff":2020,"include_same_time":False},
           {"id":"same","cutoff":2020,"include_same_time":True},
           {"id":"late","cutoff":2022,"include_same_time":True}]}
        rows=[{"id":r["id"],**{k:r[k] for k in KEYS},
               "score":None if r["exact"] is None else f"{float(Fraction(r['exact'])):.2f}"}
              for r in expected(p)]
        self.assertTrue(review(p,{"rows":rows[::-1]})["matched"])
        altered=[dict(r) for r in rows]
        altered[-1]["prior_only"]=1
        self.assertFalse(review(p,{"rows":altered})["matched"])
        self.assertFalse(review(p,{"rows":rows[:-1]})["matched"])
        self.assertFalse(review(p,{"rows":rows+[dict(rows[0],id="extra")]})["matched"])
        with self.assertRaises(ValueError):review(p,{"rows":rows+[rows[0]]})
    def test_query_bounds(self):
        p=next(controls())
        base=p["queries"][0]
        p["queries"]=[dict(base,id=str(i)) for i in range(1024)]
        self.assertEqual(len(expected(p)),1024)
        p["queries"].append(dict(base,id="overflow"))
        with self.assertRaises(ValueError):expected(p)
        p["queries"]=[base,base]
        with self.assertRaises(ValueError):expected(p)
    def test_cli(self):
        plan=next(controls())
        rows=[{"id":r["id"],**{k:r[k] for k in KEYS},
               "score":None if r["exact"] is None else f"{float(Fraction(r['exact'])):.2f}"}
              for r in expected(plan)]
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";a=Path(td)/"actual.json"
            p.write_text(json.dumps(plan));pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for actual,h,code in [({"rows":rows},pin,0),({"rows":rows[:-1]},pin,1),({"rows":rows},"0"*64,2)]:
                a.write_text(json.dumps(actual));before=p.read_bytes(),a.read_bytes()
                result=subprocess.run([sys.executable,"-S","-B","citation_horizon_batch.py",str(p),str(a),"--plan-sha256",h],
                                      capture_output=True,timeout=10)
                self.assertEqual(result.returncode,code,result.stderr)
                self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
