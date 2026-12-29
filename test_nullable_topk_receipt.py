import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from nullable_topk_receipt import select,review

class NullableTopKTests(unittest.TestCase):
    def test_mixed_order_and_large_exact_keys(self):
        plan={"order":["desc","asc"],"k":3,"rows":[
            {"id":"a","scores":[2**64-1,None]},
            {"id":"b","scores":[2**64-2,-2**63]},
            {"id":"c","scores":[2**64-1,3]},
            {"id":"d","scores":[None,-2**63]},
            {"id":"e","scores":[2**64-1,3]}]}
        self.assertEqual(select(plan),["c","e","a"])
        self.assertTrue(review(plan,["c","e","a"])["matched"])
        for bad in (["e","c","a"],["c","e"],["c","e","a","b"],["c","c","a"],["c","e","unknown"]):
            self.assertFalse(review(plan,bad)["matched"])
        plan["k"]=8
        self.assertEqual(select(plan),["c","e","a","b","d"])
    def test_invalid_plan(self):
        plan={"order":["asc"],"k":1,"rows":[{"id":"a","scores":[True]}]}
        with self.assertRaises(ValueError):select(plan)
        plan["rows"][0]["scores"]=[1.0]
        with self.assertRaises(ValueError):select(plan)
        plan["rows"][0]["scores"]=[1];plan["rows"].append({"id":"a","scores":[2]})
        with self.assertRaises(ValueError):select(plan)
    def test_cli_pinned_acceptance_and_read_only(self):
        plan={"order":["desc","desc"],"k":2,"rows":[{"id":"q1","scores":[1,1]},{"id":"q2","scores":[None,2]},{"id":"q3","scores":[None,3]}]}
        raw=json.dumps(plan).encode()
        with TemporaryDirectory() as td:
            src,out=Path(td)/"plan.json",Path(td)/"candidate.json"
            src.write_bytes(raw)
            pin=hashlib.sha256(raw).hexdigest()
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("nullable_topk_receipt.py")),str(src),str(out),"--plan-sha256",pin]
            for ids,code in ((["q1","q3"],0),(["q1","q3","q2"],1)):
                candidate=json.dumps(ids).encode();out.write_bytes(candidate)
                r=subprocess.run(cmd,capture_output=True,text=True)
                self.assertEqual(r.returncode,code,r.stderr)
                self.assertEqual(src.read_bytes(),raw)
                self.assertEqual(out.read_bytes(),candidate)
            out.write_bytes(b'["q1","q3"]')
            self.assertEqual(subprocess.run(cmd[:-1]+["0"*64],capture_output=True).returncode,2)
if __name__=="__main__":unittest.main()
