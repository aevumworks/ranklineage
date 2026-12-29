from fractions import Fraction
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from exact_kurtosis_receipt import excess,range_moments,source_moments,csv_source_moments,review,review_csv,sha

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

    def test_stream_csv_matches_explicit_oracle(self):
        with tempfile.TemporaryDirectory() as d:
            source=Path(d)/"source.csv"
            data='id,score,other\r\n1,+01,"多行\r\n文本"\r\n2,-2,normal\r\n3,,none\r\n4,4,finish\r\n'.encode()
            source.write_bytes(data)
            plan={"source_sha256":sha(data),"column":"score","null_policy":"skip_empty","absolute_tolerance":"1e-12"}
            moments,tol,receipt=csv_source_moments(plan,source)
            self.assertEqual(excess(moments),centered([1,-2,4]))
            self.assertEqual(receipt["source_rows"],4)
            self.assertEqual(receipt["skipped_empty"],1)
            observed=enc({"count":3,"value":repr(float(centered([1,-2,4])))})
            raw=enc(plan);pin=sha(raw)
            self.assertTrue(review_csv(raw,observed,pin,source)["matched"])
            self.assertFalse(review_csv(raw,enc({"count":4,"value":"-1.5"}),pin,source)["matched"])
            with self.assertRaises(ValueError):csv_source_moments(dict(plan,null_policy="reject_empty"),source)
            with self.assertRaises(ValueError):csv_source_moments(dict(plan,source_sha256="0"*64),source)
            self.assertEqual(source.read_bytes(),data)
            a,b=Path(d)/"a.json",Path(d)/"b.json";a.write_bytes(raw);b.write_bytes(observed)
            cmd=[sys.executable,"-S","-B","exact_kurtosis_receipt.py",str(a),str(b),
                 "--require-approved-sha256",pin,"--source-csv",str(source)]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            source.write_bytes(data.replace(b"+01",b"+02"))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)

    def test_stream_csv_rejects_unsupported_sources(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"data.csv"
            for raw in (b"score,score\n1,2\n",b"score,id\n1\n",b"score\n1.0\n",b"score\n 1\n",
                        b"score\ntrue\n",b"score\n9223372036854775808\n",b"score\n\0\n",
                        b"score,id\n1,\xff\n",b'score,id\n1,"unterminated',b"\xef\xbb\xbfscore\n1\n"):
                with self.subTest(raw=raw):
                    p.write_bytes(raw)
                    plan={"source_sha256":sha(raw),"column":"score","null_policy":"reject_empty","absolute_tolerance":"0"}
                    with self.assertRaises((ValueError,UnicodeError,__import__("csv").Error)):csv_source_moments(plan,p)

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
