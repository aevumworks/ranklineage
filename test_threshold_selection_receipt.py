from fractions import Fraction
import importlib.util
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from threshold_selection_receipt import assess,choose,evaluate,roster


class ThresholdSelectionTests(unittest.TestCase):
    def test_grouped_exact_threshold_matches_exhaustive_oracle(self):
        for truths in itertools.product((False,True),repeat=4):
            if len(set(truths))<2:continue
            for scores in itertools.product(("0","1/2","1"),repeat=4):
                rows=roster([{"id":str(i),"truth":t,"score":s} for i,(t,s) in enumerate(zip(truths,scores))])
                candidates={score for _,score in rows.values()}|{Fraction(1)}
                expected=max(candidates,key=lambda t:(Fraction(evaluate(rows,t)["f1"]),t))
                actual,metric=choose(rows)
                self.assertEqual(actual,expected)
                self.assertEqual(metric,Fraction(evaluate(rows,expected)["f1"]))

    def test_selection_and_diagnostic_are_separate(self):
        cal=[{"id":"c1","truth":True,"score":"1/2"},{"id":"c2","truth":False,"score":"0"}]
        test=[{"id":"t1","truth":True,"score":"0"},{"id":"t2","truth":False,"score":"1/2"}]
        a=assess(cal,test);b=assess(cal,test,diagnostic=True)
        self.assertEqual(a["calibration_selected_threshold"],"1/2")
        self.assertEqual(a["heldout"]["f1"],"0")
        self.assertEqual(b["test_optimized_diagnostic"]["f1"],"2/3")
        self.assertNotIn("test_optimized_diagnostic",a)
        self.assertEqual(b["heldout"],a["heldout"])
        with tempfile.TemporaryDirectory() as td:
            p=Path(td);l=p/"cal.json";r=p/"test.json"
            l.write_text(json.dumps(cal));r.write_text(json.dumps(test))
            proc=subprocess.run([sys.executable,"-S","-B","threshold_selection_receipt.py",str(l),str(r)],capture_output=True)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout),a)
            for invalid in (cal,test+test,[{"id":"a","truth":True,"score":"1"},{"id":"b","truth":True,"score":"1"}]):
                r.write_text(json.dumps(invalid))
                proc=subprocess.run([sys.executable,"-S","-B","threshold_selection_receipt.py",str(l),str(r)],capture_output=True)
                self.assertEqual(proc.returncode,2)

    @unittest.skipUnless(importlib.util.find_spec("sklearn") and importlib.util.find_spec("numpy"),
                         "optional native Digits dependencies")
    def test_native_fixed_digit_thresholds(self):
        from digits_threshold_selection_replay import replay
        a=replay();b=json.loads(Path("digits-threshold-selection-observed.json").read_text())
        self.assertEqual(a,b)
        self.assertEqual(a["winner_changes"],1)
        case=next(x for x in a["cases"] if x["seed"]==44)
        self.assertEqual((case["heldout_winner"],case["test_optimized_winner"]),("9","3"))


if __name__=="__main__":unittest.main()
