import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from binomial_interval_receipt import endpoint, receipt

HERE = Path(__file__).resolve().parent
EX = HERE / "examples/binomial-interval"


class BinomialIntervalTests(unittest.TestCase):
    def test_one_trial_closed_form(self):
        lo, hi = endpoint(1,1,"0.05","larger")
        self.assertLessEqual(lo,.05)
        self.assertGreaterEqual(hi,.05)
        lo, hi = endpoint(0,1,"0.05","smaller")
        self.assertLessEqual(lo,.95)
        self.assertGreaterEqual(hi,.95)

    def test_boundary(self):
        self.assertEqual(endpoint(0,30,"0.05","larger"),(0,0))
        self.assertEqual(endpoint(30,30,"0.05","smaller"),(1,1))

    def test_reflection(self):
        for k in range(12):
            lo,hi=endpoint(k,12,"0.2","larger")
            a,b=endpoint(12-k,12,"0.2","smaller")
            self.assertEqual((a,b),(1-hi,1-lo))

    def test_invalid(self):
        for args in ((True,1,.1,"larger"),(2,1,.1,"larger"),(1,201,.1,"smaller"),(1,2,0,"larger"),(1,2,.1,"two-sided")):
            with self.assertRaises(ValueError):
                endpoint(*args)
        for bounds in ([float("nan"),1],[True,1],[1]):
            with self.assertRaises(ValueError):
                receipt(1,2,.1,"larger",bounds)

    def test_native_files(self):
        plan=EX/"plan.json"
        digest="19719555e928e2ef31a291bf7bbe8ba3791d154d5c9eaa8a221b059bc0d556a2"
        self.assertEqual(hashlib.sha256(plan.read_bytes()).hexdigest(),digest)
        for name,expected in (("native",1),("control",0)):
            p=subprocess.run([sys.executable,"-S",str(HERE/"binomial_interval_receipt.py"),
                              str(plan),str(EX/(name+".json")),"--plan-sha256",digest],
                              capture_output=True,text=True)
            self.assertEqual(p.returncode,expected,p.stderr)
            data=json.loads(p.stdout)
            self.assertTrue(all(row["accepted"]==(expected==0) for row in data.values()))
