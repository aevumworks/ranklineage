import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from group_min_count_receipt import expected,review,sha

def enc(x):return json.dumps(x,sort_keys=True).encode()

class GroupMinCountTests(unittest.TestCase):
    def setUp(self):
        self.plan={"rows":[["a",4],["b",9],["a",None],["c",None],["a",-3]],"min_count":2,"skip_nulls":True}
        self.raw=enc(self.plan);self.pin=sha(self.raw)
        # Independently specified result; do not build the expected fixture using expected().
        self.result=[
            {"group":"a","count":2,"min":-3,"max":4,"min_max":{"min":-3,"max":4},"first":4,"last":-3,"first_last":{"first":4,"last":-3}},
            {"group":"b","count":1,"min":None,"max":None,"min_max":{"min":None,"max":None},"first":None,"last":None,"first_last":{"first":None,"last":None}},
            {"group":"c","count":0,"min":None,"max":None,"min_max":{"min":None,"max":None},"first":None,"last":None,"first_last":{"first":None,"last":None}},
        ]
    def test_exact_roster_order_and_null_structure(self):
        self.assertTrue(review(self.raw,enc(self.result[::-1]),self.pin)["matched"])
        bad=json.loads(enc(self.result))
        bad[1]["first"]=9
        bad[1]["min_max"]=None
        bad[2]["count"]=False
        r=review(self.raw,enc(bad),self.pin)
        self.assertEqual(r["different_fields"],[{"group":"b","field":"min_max"},{"group":"b","field":"first"},{"group":"c","field":"count"}])
        self.assertEqual(review(self.raw,enc(self.result[:2]),self.pin)["missing_groups"],["c"])
        extra=dict(self.result[2],group="d")
        self.assertEqual(review(self.raw,enc(self.result+[extra]),self.pin)["extra_groups"],["d"])
        with self.assertRaises(ValueError):review(self.raw,enc(self.result+[self.result[0]]),self.pin)
        order=dict(self.plan,rows=list(reversed(self.plan["rows"])))
        r=review(enc(order),enc(self.result),sha(enc(order)))
        self.assertEqual({d["field"] for d in r["different_fields"]},{"first","last","first_last"})

    def test_boundary_and_explicit_input(self):
        at_zero=dict(self.plan,min_count=0)
        self.assertEqual(expected(at_zero)["b"]["min"],9)
        self.assertIsNone(expected(at_zero)["c"]["min"])
        self.assertEqual(expected(at_zero)["c"]["min_max"],{"min":None,"max":None})
        for bad in (dict(self.plan,min_count=True),dict(self.plan,skip_nulls=False),
                    dict(self.plan,rows=[["a",True]]),dict(self.plan,rows=[["a",2**63]]),
                    dict(self.plan,rows=[["",1]])):
            with self.assertRaises(ValueError):expected(bad)
        with self.assertRaises(ValueError):review(self.raw,enc(self.result),"0"*64)
        with self.assertRaises(ValueError):review(self.raw,b'[{"group":"a","group":"b"}]',self.pin)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"a.json";b=Path(d)/"b.json"
            a.write_bytes(self.raw);b.write_bytes(enc(self.result))
            cmd=[sys.executable,"-S","-B","group_min_count_receipt.py",str(a),str(b),"--require-approved-sha256",self.pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            b.write_bytes(enc(self.result[:2]))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            b.write_bytes(b"[] 1")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
