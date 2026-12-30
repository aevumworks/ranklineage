import csv
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from forecast_roster_receipt import review,decimal

HEADER=["question","low","middle","high"]
P=json.dumps({"id_column":HEADER[0],"quantile_columns":HEADER[1:],"questions":{"a":"s1","b":"s1","c":"s2"}}).encode()
PIN=sha256(P).hexdigest()
def data(rows):
    f=StringIO(newline=""); w=csv.writer(f);w.writerow(HEADER);w.writerows(rows)
    return f.getvalue().encode()
R=[["a","0","1","2"],["b","0","1","2"],["c","0","1","2"]]

class Tests(unittest.TestCase):
    def test_match_order_and_group(self):
        for rows in (R,R[::-1]):
            r=review(P,data(rows),PIN);self.assertTrue(r["matched"]);self.assertEqual(r["study_counts"],{"s1":2,"s2":1})
    def test_equal_row_counts_not_evidence(self):
        r=review(P,data([R[0],R[0],R[2]]),PIN)
        self.assertFalse(r["matched"]);self.assertEqual((r["missing_ids"],r["duplicate_ids"]),(["b"],["a"]))
        r=review(P,data([R[0],R[1],["z","0","1","2"]]),PIN)
        self.assertEqual((r["missing_count"],r["unexpected_count"]),(1,1))
    def test_exact_and_nonfinite(self):
        for values,reason in ((["9007199254740993","9007199254740992","9007199254740994"],"descending_quantiles"),
                              (["1e-20","0","1e-20"],"descending_quantiles"),
                              (["0","NaN","2"],"invalid_decimal"),(["0","inf","2"],"invalid_decimal"),
                              (["0","1_000","2"],"invalid_decimal"),(["0"," 1","2"],"invalid_decimal")):
            r=review(P,data([["a",*values],*R[1:]]),PIN)
            self.assertEqual(r["invalid_rows"][0]["reason"],reason)
        self.assertEqual(decimal("-0"),decimal("0.000"))
    def test_plan_pin_and_duplicate_field(self):
        with self.assertRaises(ValueError):review(P,data(R),"0"*64)
        p=P.replace(b'"a": "s1"',b'"a": "s1", "a": "s2"')
        with self.assertRaises(ValueError):review(p,data(R),sha256(p).hexdigest())
    def test_strict_header_and_row(self):
        for raw in (b"question,high,middle,low\na,1,2,3\n",b"question,low,middle,high\na,1,2\n"):
            with self.assertRaises(ValueError):review(P,raw,PIN)
    def test_cli_exit_codes(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"plan.json";s=Path(t)/"pred.csv";p.write_bytes(P)
            base=[sys.executable,"-B","forecast_roster_receipt.py",str(p),str(s),"--require-plan-sha256",PIN]
            for rr,status in ((R,0),(R[:-1],1)):
                s.write_bytes(data(rr));q=subprocess.run(base,capture_output=True)
                self.assertEqual(q.returncode,status,q.stderr)
                self.assertEqual(json.loads(q.stdout),review(P,s.read_bytes(),PIN))
            s.write_bytes(b"bad");self.assertEqual(subprocess.run(base,capture_output=True).returncode,2)

if __name__=="__main__":unittest.main()
