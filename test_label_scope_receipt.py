import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from label_scope_receipt import compare

class LabelScopeTests(unittest.TestCase):
    def test_truth_cohort_and_matrix_rank(self):
        rows=[{"id":str(i),"truth":"a","a":"a" if i<8 else "b","b":"a" if i<5 else "outside"} for i in range(10)]
        result=compare(rows,["a","b"])
        self.assertEqual((result["truth_selected_winner"],result["matrix_winner"]),("a","b"))
        self.assertEqual(result["b"]["truth_selected_prediction_outside"],5)
        self.assertEqual(compare(list(reversed(rows)),["b","a"]),result)
        outside={"id":"x","truth":"outside","a":"a","b":"b"}
        r=compare(rows+[outside],["a","b"])
        self.assertEqual(r["truth_outside_rows"],1)
        self.assertEqual(r["a"]["truth_outside_prediction_inside"],1)
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"fixture.json";p.write_text(json.dumps(rows),encoding="utf-8")
            args=[sys.executable,"-S","-B","label_scope_receipt.py",str(p),"--label","a","--label","b"]
            out=subprocess.run(args,capture_output=True)
            self.assertEqual(out.returncode,0)
            self.assertEqual(json.loads(out.stdout),result)
            self.assertEqual(subprocess.run(args+["--require-equal-population"],capture_output=True).returncode,1)
            p.write_text(json.dumps(rows+rows),encoding="utf-8")
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,2)

    def test_zero_matrix_has_no_winner(self):
        r=compare([{"id":"1","truth":"a","a":"outside","b":"a"}],["a"])
        self.assertIsNone(r["matrix_winner"]);self.assertIsNone(r["winner_differs"])
        with self.assertRaises(ValueError):
            compare([{"id":"1","truth":"a","a":"a","b":"a"}],["other"])

    @unittest.skipUnless(importlib.util.find_spec("sklearn") and importlib.util.find_spec("numpy"),"optional native replay")
    def test_native_digits_label_scope(self):
        from digits_label_scope_replay import replay
        result=replay()
        self.assertEqual(result,json.loads(Path("digits-label-scope-observed.json").read_text()))
        self.assertEqual(result["pair_checks"],100)
        self.assertEqual(len(result["changes"]),8)
        self.assertTrue(all(x["truth_winner"]=="tie" for x in result["changes"]))
