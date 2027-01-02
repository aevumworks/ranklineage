import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest
from bin_extrema_csv import review

ROOT=Path(__file__).parent
EX=ROOT/"examples/bin-summary-csv"

class Summary(unittest.TestCase):
    def setUp(self):
        self.raw=(EX/"approved.json").read_bytes();self.plan=json.loads(self.raw)
        self.good=(EX/"explicit_policy.csv").read_bytes()
        self.bad=(EX/"filtered_counts.csv").read_bytes()
    def test_count_loss(self):
        self.assertTrue(review(self.plan,self.good)["matched"])
        r=review(self.plan,self.bad);self.assertFalse(r["matched"])
        self.assertTrue(all(d["fields"]==["count"] for d in r["differences"]))
    def test_roster(self):
        lines=self.good.splitlines()
        self.assertTrue(review(self.plan,b"\n".join([lines[0],*reversed(lines[1:])])+b"\n")["matched"])
        self.assertFalse(review(self.plan,b"\n".join(lines[:-1])+b"\n")["matched"])
        with self.assertRaises(ValueError):review(self.plan,self.good+lines[-1]+b"\n")
        with self.assertRaises(ValueError):review(self.plan,self.good.replace(b"count",b"wrong",1))
    def test_cli(self):
        pin=hashlib.sha256(self.raw).hexdigest()
        for name,wanted in [("explicit_policy.csv",0),("filtered_counts.csv",1)]:
            path=EX/name;before=path.read_bytes()
            p=subprocess.run([sys.executable,"-S","-B",str(ROOT/"bin_extrema_csv.py"),str(EX/"approved.json"),str(path),"--plan-sha256",pin],capture_output=True,text=True)
            self.assertEqual(p.returncode,wanted)
            self.assertEqual(json.loads(p.stdout),review(self.plan,before))
            self.assertEqual(path.read_bytes(),before)
