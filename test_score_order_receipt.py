from fractions import Fraction
from importlib.util import find_spec
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from score_order_receipt import compare,score


class ScoreOrderTests(unittest.TestCase):
    def test_exact_transitions_and_roster(self):
        a={"p":(1,score("0.51")),"n":(0,score("0.49")),"q":(0,score("0.51"))}
        b={"p":(1,score("0.5")),"n":(0,score("0.5")),"q":(0,score("0.6"))}
        r=compare(a,b)
        self.assertEqual(r["transitions_loss_tie_win"],[[0,0,0],[1,0,0],[0,1,0]])
        self.assertEqual((r["reference_auc"],r["candidate_auc"],r["auc_delta"]),("3/4","1/4","-1/2"))
        self.assertEqual((r["new_ties"],r["broken_ties"],r["changed_pairs"]),(1,1,2))
        self.assertEqual(compare(a,dict(reversed(list(a.items()))))["changed_pairs"],0)
        for invalid in ({},dict(b,p=(0,score(".5")))):
            with self.assertRaises(ValueError):compare(a,invalid)
        for invalid in ("NaN","Infinity","1.1","-0.1","0.5junk"):
            with self.assertRaises(ValueError):score(invalid)
        with TemporaryDirectory() as td:
            src=Path(td)/"original.csv";dst=Path(td)/"candidate.csv"
            src.write_text("id,label,score\np,1,.51\nn,0,.49\nq,0,.51\n",encoding="utf-8")
            dst.write_text("id,label,score\nq,0,.6\np,1,.5\nn,0,.5\n",encoding="utf-8")
            com=[sys.executable,"-S","-B","score_order_receipt.py",str(src),str(dst)]
            out=subprocess.run(com,capture_output=True,text=True)
            self.assertEqual(out.returncode,1);self.assertEqual(json.loads(out.stdout),r)
            dst.write_bytes(src.read_bytes())
            self.assertEqual(subprocess.run(com,capture_output=True).returncode,0)
            dst.write_text(dst.read_text()+"p,1,.51\n")
            out=subprocess.run(com,capture_output=True,text=True)
            self.assertEqual(out.returncode,2);self.assertEqual(out.stdout,"")

    def test_exhaustive_single_pair_and_equal_auc_changed_order(self):
        for i in range(3):
            for j in range(3):
                a={"p":(1,score(str(i/2))),"n":(0,score(".5"))}
                b={"p":(1,score(str(j/2))),"n":(0,score(".5"))}
                r=compare(a,b)
                self.assertEqual(r["transitions_loss_tie_win"][i][j],1)
                self.assertEqual(Fraction(r["auc_delta"]),Fraction(j-i,2))
        a={"p":(1,score(".5")),"n1":(0,score(".4")),"n2":(0,score(".6"))}
        b={k:(v[0],score(".5")) for k,v in a.items()}
        r=compare(a,b)
        self.assertEqual((r["auc_delta"],r["changed_pairs"],r["new_ties"]),("0",2,2))

    @unittest.skipUnless(find_spec("sklearn") and find_spec("numpy"),"optional native replay")
    def test_native_precision_changes_auc(self):
        from digits_score_precision import replay
        r=replay()
        self.assertEqual(r["test_rows"],540)
        self.assertEqual(len(r["groups"]),6)
        self.assertTrue(all(len(x["cases"])==10 for x in r["groups"].values()))
        for projection in ("float32","float16","rounded_3"):
            g=r["groups"]["gaussian_nb_"+projection]
            self.assertGreater(g["new_ties"],0)
            self.assertGreater(g["changed_auc_classes"],0)
        print(json.dumps({k:{a:v for a,v in g.items() if a!="cases"} for k,g in r["groups"].items()},sort_keys=True))
        # Do not require bitwise equality of predictions across numerical backends.
        self.assertTrue(all(Fraction(c["auc_delta"])==Fraction(c["candidate_auc"])-Fraction(c["reference_auc"])
                            for g in r["groups"].values() for c in g["cases"]))
