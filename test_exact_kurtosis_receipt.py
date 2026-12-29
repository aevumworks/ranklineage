from fractions import Fraction
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from exact_kurtosis_receipt import excess,range_moments,source_moments,review,sha

def enc(x):return json.dumps(x,sort_keys=True).encode()

def centered(values):
    if not values:return None
    mean=Fraction(sum(values),len(values));d=[Fraction(v)-mean for v in values]
    m2=sum(x*x for x in d)/len(d)
    return None if m2==0 else (sum(x**4 for x in d)/len(d))/(m2*m2)-3

class ExactKurtosisTests(unittest.TestCase):
    def test_range_formulas_against_direct_rationals(self):
        for start,step,count in itertools.product((-100,-1,0,7,2**60),(-3,-1,0,2,5),range(12)):
            values=[start+i*step for i in range(count)]
            stats=range_moments(start,step,count)
            self.assertEqual(stats,tuple(sum(v**p for v in values) for p in range(5)))
            self.assertEqual(excess(stats),centered(values))
        for values in ([1,1,2,9],[-7,0,2,9,9],[2**63-1,-2**63,2**62],[5]*4,[]):
            for i in range(len(values)+1):
                plan={"segments":[{"values":values[:i]},{"values":values[i:][::-1]}],"absolute_tolerance":"0"}
                self.assertEqual(excess(source_moments(plan)[0]),centered(values))

    def test_boundary_exact_partition_and_reject_nonfinite(self):
        for n in (2**21-2,2**21,2**21+2,2**22,10**9):
            plans=[
                [{"start":0,"step":1,"count":n}],
                [{"start":0,"step":1,"count":n//2},{"start":n//2,"step":1,"count":n-n//2}],
                [{"start":0,"step":2,"count":n//2},{"start":1,"step":2,"count":n//2}],
                [{"start":2**60,"step":1,"count":n}],
            ]
            for segments in plans:
                plan={"segments":segments,"absolute_tolerance":"1e-9"}
                expected=Fraction(-6*(n*n+1),5*(n*n-1))
                self.assertEqual(excess(source_moments(plan)[0]),expected)
                raw=enc(plan);pin=sha(raw)
                self.assertTrue(review(raw,enc({"count":n,"value":repr(float(expected))}),pin)["matched"])
                self.assertFalse(review(raw,enc({"count":n+1,"value":repr(float(expected))}),pin)["matched"])
                for invalid in ("-2.325","inf","nan",None):
                    self.assertFalse(review(raw,enc({"count":n,"value":invalid}),pin)["matched"])

    def test_undefined_bounds_and_cli(self):
        plan={"segments":[{"values":[7,7,7]}],"absolute_tolerance":"0"}
        raw=enc(plan);pin=sha(raw)
        self.assertTrue(review(raw,enc({"count":3,"value":None}),pin)["matched"])
        self.assertFalse(review(raw,enc({"count":3,"value":"nan"}),pin)["matched"])
        for bad in ({"start":2**63-1,"step":1,"count":2},{"start":0,"step":1,"count":10**9+1},{"values":[True]}):
            with self.assertRaises(ValueError):source_moments(dict(plan,segments=[bad]))
        with self.assertRaises(ValueError):review(raw,enc({"count":3,"value":None}),"0"*64)
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b";a.write_bytes(raw);b.write_bytes(enc({"count":3,"value":None}))
            cmd=[sys.executable,"-S","-B","exact_kurtosis_receipt.py",str(a),str(b),"--require-approved-sha256",pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            b.write_bytes(enc({"count":3,"value":"nan"}))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            b.write_bytes(b'{"count":3,"value":1.0}')
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
