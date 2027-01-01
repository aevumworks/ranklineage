import hashlib
import json
from pathlib import Path
import unittest
from queue_owner_receipt import review

PIN="07c82490f184ab4cbf322f9690e111324fc27279faf89433615c332bfb9c70a3"

class QueueTests(unittest.TestCase):
    def test_actual_mock_trace(self):
        raw=Path(__file__).with_name("linkwarden-queue-observed.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),PIN)
        for case in json.loads(raw)["cases"]:
            listed=list(range(1,len(case["counts"])+1))
            plan={"listed_users":listed,"links":[{"id":i*1000+j+1,"owner":i} for i,n in enumerate(case["counts"],1) for j in range(n)],
                  "max_links":case["maxLinks"],"policy":"picked_owners"}
            a,b=case["original"],case["candidate"]
            self.assertEqual(a["linkIds"],b["linkIds"])
            for k in (a,b):
                result=review(plan,{"picked_ids":k["linkIds"],"user_ids":k["userIds"]})
                self.assertEqual(result["selected_owners"],k["selectedOwners"])
                expected=case["change"]=="none" or (k["variant"]=="original" and case["change"]=="after-user-list")
                self.assertEqual(result["matched"],expected)
    def test_cli(self):
        import subprocess,sys,tempfile
        plan={"listed_users":[1,2],"links":[{"id":10,"owner":1},{"id":20,"owner":2}],"max_links":1,"policy":"picked_owners"}
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"p.json";a=Path(td)/"a.json"
            p.write_text(json.dumps(plan));a.write_text('{"picked_ids":[10],"user_ids":[1]}')
            before=p.read_bytes(),a.read_bytes()
            args=[sys.executable,"-S","-B","queue_owner_receipt.py",str(p),str(a),"--plan-sha256"]
            for pin,code in [(hashlib.sha256(before[0]).hexdigest(),0),("0"*64,2)]:
                r=subprocess.run(args+[pin],capture_output=True,timeout=10)
                self.assertEqual(r.returncode,code,r.stderr)
            self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
    def test_policy_and_limits(self):
        plan={"listed_users":[1,2],"links":[{"id":10,"owner":1},{"id":20,"owner":2}],"max_links":1,"policy":"picked_owners"}
        self.assertTrue(review(plan,{"picked_ids":[10],"user_ids":[1]})["matched"])
        self.assertFalse(review(plan,{"picked_ids":[10],"user_ids":[1,2]})["matched"])
        plan["policy"]="listed_users"
        self.assertTrue(review(plan,{"picked_ids":[10],"user_ids":[1,2]})["matched"])
        self.assertFalse(review(plan,{"picked_ids":[10,20],"user_ids":[1,2]})["matched"])
        with self.assertRaises(ValueError):review(plan,{"picked_ids":[10,10],"user_ids":[1]})
