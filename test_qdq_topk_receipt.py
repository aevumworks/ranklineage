import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from qdq_topk_receipt import expected, review


class QDQTests(unittest.TestCase):
    def test_tie_even_at_exact_step_and_strict_control(self):
        ids=["A","B","C","D"]
        one=expected([2,4,6,10],ids,1,4)
        self.assertEqual(one["codes"],[0,1,2,2])
        self.assertEqual(one["cutoff_gap_units"],4)
        self.assertEqual(one["float_ids"],["D"])
        self.assertEqual(one["qdq_ids"],["C"])
        two=expected([2,4,6,10],ids,2,4)
        self.assertTrue(two["membership_preserved"])
        self.assertFalse(two["order_preserved"])
        self.assertTrue(expected([2,4,6,11],ids,1,4)["order_preserved"])

    def test_conformance_separate_from_preservation(self):
        case={"scores":[2,4,6,10],"ids":["A","B","C","D"],"k":2}
        plan={"step_units":4,"cases":[case]}
        good={"codes":[0,1,2,2],"float_ids":["D","C"],"qdq_ids":["C","D"]}
        self.assertTrue(review(plan,[good])["matched"])
        self.assertTrue(review(plan,[good],"membership")["matched"])
        self.assertFalse(review(plan,[good],"order")["matched"])
        bad={**good,"qdq_ids":["D","C"]}
        self.assertFalse(review(plan,[bad])["matched"])
        self.assertEqual(review(plan,[bad])["first_mismatches"],[{"case_index":0,"fields":["qdq_ids"]}])
        with self.assertRaises(ValueError):
            review(plan,[{**good,"codes":[False,1,2,2]}])
        with self.assertRaises(ValueError):
            expected([0,1024],["A","B"],1,4)
        with self.assertRaises(ValueError):
            expected([0,1],["A","A"],1,4)

    def test_cli_explicit_pin_and_policy(self):
        plan={"step_units":4,"cases":[{"scores":[2,4,6,10],"ids":["A","B","C","D"],"k":1}]}
        actual=[{"codes":[0,1,2,2],"float_ids":["D"],"qdq_ids":["C"]}]
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a.json",Path(d)/"b.json"
            a.write_text(json.dumps(plan),encoding="utf8")
            b.write_text(json.dumps(actual),encoding="utf8")
            pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B","qdq_topk_receipt.py",str(a),str(b),"--require-plan-sha256"]
            for digest,mode,status in ((pin,"none",0),(pin,"membership",1),(pin,"order",1),("0"*64,"none",2)):
                r=subprocess.run(cmd+[digest,"--require-preservation",mode],capture_output=True)
                self.assertEqual(r.returncode,status,r.stderr)
            b.write_text('[{"codes":[0,1,2,2],"float_ids":["D"],"qdq_ids":["C"],"qdq_ids":["D"]}]',encoding="utf8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,2)
