import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from suite_declaration_receipt import review,sha


def raw(x):return json.dumps(x,sort_keys=True).encode()


class SuiteDeclarationTests(unittest.TestCase):
    def setUp(self):
        self.s={"suite_id":"fixture","cases":[
            {"id":i,"game":"g","task":"t","split":split,"reference_actions":2,
             "action_budget":4,"time_budget_ms":100,"seed":j}
            for j,(i,split) in enumerate((("s","standard"),("h","holdout")))]}
        self.a=raw(self.s);self.pin=sha(self.a)
    def test_same_roster_changed_semantics(self):
        r=copy.deepcopy(self.s);r["cases"].reverse()
        self.assertTrue(review(self.a,raw(r),self.pin)["matched"])
        for key,value in (("game","g2"),("task","t2"),("split","holdout"),
                          ("reference_actions",3),("action_budget",5),("time_budget_ms",101)):
            r=copy.deepcopy(self.s);r["cases"][0][key]=value
            x=review(self.a,raw(r),self.pin)
            self.assertFalse(x["matched"]);self.assertTrue(x["same_suite_id"])
            self.assertEqual(x["missing_cases"],0);self.assertEqual(x["changed_selected_fields"][key],1)
        r=copy.deepcopy(self.s);r["cases"][0]["seed"]=False
        self.assertEqual(review(self.a,raw(r),self.pin)["changed_shared_cases"],1)
        r=copy.deepcopy(self.s);r["policy"]="another"
        self.assertFalse(review(self.a,raw(r),self.pin)["top_level_declarations_match"])
    def test_invalid_plan_and_cli(self):
        for r in ({**self.s,"cases":[self.s["cases"][0]]*2},
                  {**self.s,"cases":[{**self.s["cases"][0],"reference_actions":True}]},
                  {**self.s,"cases":[{**self.s["cases"][0],"seed":1.5}]}):
            with self.assertRaises(ValueError):review(self.a,raw(r),self.pin)
        with self.assertRaises(ValueError):review(self.a,self.a,"0"*64)
        with self.assertRaises(ValueError):review(self.a,b'{"suite_id":"x","suite_id":"y"}',self.pin)
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"approved.json";b=Path(d)/"observed.json"
            a.write_bytes(self.a);b.write_bytes(self.a)
            cmd=[sys.executable,"-S","-B","suite_declaration_receipt.py",str(a),str(b),
                 "--require-approved-sha256",self.pin]
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertTrue(json.loads(p.stdout)["matched"])
            b.write_bytes(raw({"suite_id":"fixture","cases":[self.s["cases"][0]]}))
            p=subprocess.run(cmd,capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,1,p.stderr)
            self.assertEqual(json.loads(p.stdout)["missing_cases"],1)
            p=subprocess.run(cmd[:-1]+["0"*64],capture_output=True,text=True,timeout=10)
            self.assertEqual(p.returncode,2)
            self.assertEqual(a.read_bytes(),self.a)

if __name__=="__main__":unittest.main()
