from fractions import Fraction
import importlib.util
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from coverage_receipt import compare,curve


class CoverageReceiptTests(unittest.TestCase):
    def test_whole_groups_match_independent_threshold_counts(self):
        for scores in itertools.product((Fraction(0),Fraction(1,2),Fraction(1)),repeat=4):
            for truths in itertools.product((False,True),repeat=4):
                rows=list(zip(scores,truths))
                expected=[(t,sum(q>=t for q,_ in rows),sum(q>=t and c for q,c in rows))
                          for t in sorted(set(scores),reverse=True)]
                self.assertEqual(curve(rows),expected)

    def test_distinct_coverage_and_no_arbitrary_tie_split(self):
        r=[{"id":str(i),"a_confidence":a,"a_correct":ca,"b_confidence":b,"b_correct":cb}
           for i,(a,ca,b,cb) in enumerate([("1",True,"1",True),("1",False,"1/2",True),("1/2",True,"1/2",False)])]
        x=compare(r,"1","1/3")
        self.assertEqual(x["joint_positive_accepted_counts"],[3])
        self.assertFalse(x["fixed_confidence_threshold"]["equal_coverage"])
        self.assertEqual(x["at_minimum_coverage"]["a"]["accepted"],2)
        self.assertEqual(x["at_minimum_coverage"]["b"]["accepted"],1)
        self.assertEqual(compare(list(reversed(r)),"1","1/3"),x)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"rows.json";p.write_text(json.dumps(r))
            command=[sys.executable,"-S","-B","coverage_receipt.py",str(p),"--threshold","1","--min-coverage","1/3"]
            out=subprocess.run(command,capture_output=True)
            self.assertEqual(out.returncode,0,out.stderr)
            self.assertEqual(json.loads(out.stdout),x)
            p.write_text(json.dumps(r+r))
            self.assertEqual(subprocess.run(command,capture_output=True).returncode,2)
        empty=compare([dict(row,a_confidence="0",b_confidence="0") for row in r],"1","1")
        self.assertIsNone(empty["fixed_confidence_threshold"]["higher_conditional_accuracy"])
        self.assertIsNone(empty["fixed_confidence_threshold"]["a"]["conditional_accuracy"])

    @unittest.skipUnless(importlib.util.find_spec("sklearn") and importlib.util.find_spec("numpy"),"optional native replay")
    def test_native_digits_coverage(self):
        from digits_coverage_replay import replay
        r=replay()
        self.assertEqual(r,json.loads(Path("digits-coverage-observed.json").read_text()))
        self.assertEqual(r["fixed_threshold_conditional_reversals"],5)
        self.assertTrue(all(c["report"]["joint_positive_accepted_counts"]==[540] for c in r["cases"]))
