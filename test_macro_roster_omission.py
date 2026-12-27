from collections import Counter
from fractions import Fraction
import importlib.util
from itertools import combinations
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest

from macro_roster_omission import assess
from macro_roster_receipt import compare


class MacroOmissionTests(unittest.TestCase):
    def test_group_multiplicity_equals_independent_row_enumeration(self):
        rows=[{"id":str(i),"truth":t,"predictions":{"a":a,"b":b}}
              for i,(t,a,b) in enumerate(zip("001110","000220","000000"))]
        r=assess(rows,["0","1"],"a","b")
        for k,report in zip((1,2),r["cases"]):
            expected=Counter()
            for removed in combinations(range(len(rows)),k):
                retained=[row for i,row in enumerate(rows) if i not in removed]
                base=compare(retained,["0","1"])
                def w(policy):
                    x,y=[Fraction(base["models"][m][policy+"_macro_f1"]) for m in ("a","b")]
                    return "a" if x>y else "b" if y>x else "tie"
                expected[w("fixed"),w("observed")]+=1
            self.assertEqual({(x["fixed"],x["observed"]):x["count"] for x in report["winner_pairs"]},expected)
        with self.assertRaises(ValueError):assess(rows,["0","1"],"a","a")
        rare=[{**row,"truth":"1" if i==0 else "0"} for i,row in enumerate(rows)]
        rare_report=assess(rare,["0","1"],"a","b")
        self.assertEqual(sum(x["count"] for x in rare_report["cases"][1]["winner_pairs"]),15)
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"pairs.json";path.write_text(json.dumps(rows),encoding="utf8")
            argv=[sys.executable,"macro_roster_omission.py",str(path),"--label","0","--label","1",
                  "--model-a","a","--model-b","b"]
            p=subprocess.run(argv,capture_output=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout),r)
            path.write_text("[]",encoding="utf8")
            p=subprocess.run(argv,capture_output=True)
            self.assertEqual(p.returncode,2)

    @unittest.skipUnless(importlib.util.find_spec("sklearn"),"optional sklearn")
    def test_native_macro_omission(self):
        from digits_macro_omission_replay import replay
        r=replay()
        self.assertEqual(r,json.loads(Path("digits-macro-omission-observed.json").read_text()))
        self.assertEqual(r["cohort_rows"],106)
        self.assertEqual(r["joint_outcome_groups"],7)
        self.assertEqual([row["paired_row_subsets"] for row in r["cases"]],[106,5565])
        self.assertEqual([row["strict_policy_reversals"] for row in r["cases"]],[103,5254])
