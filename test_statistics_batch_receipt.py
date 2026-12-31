import json,hashlib,subprocess,sys,unittest
from pathlib import Path
from statistics_batch_receipt import review
ROOT=Path(__file__).resolve().parent
D=ROOT/"examples/statistics-batch"
def fixture(n):return json.loads((D/(n+".json")).read_text())
class BatchStatsTest(unittest.TestCase):
    def test_matching_and_mismatching(self):
        p=fixture("plan")
        self.assertTrue(review(p,fixture("matching"))["match"])
        r=review(p,fixture("mismatching"))
        self.assertFalse(r["match"]);self.assertEqual([x["status"] for x in r["results"]],["mismatch"]*3)
    def test_roster(self):
        p=fixture("plan");o=fixture("matching")
        self.assertEqual(review(p,o[1:])["results"][0]["status"],"missing")
        self.assertEqual(review(p,o+[{"id":"extra","observed":1}])["extra_ids"],["extra"])
        with self.assertRaises(ValueError):review(p,o+o)
        self.assertEqual(review(p,[] )["results"][0]["status"],"missing")
        o[0]["observed"]=None
        self.assertEqual(review(p,o)["results"][0]["status"],"unavailable")
    def test_cli(self):
        plan=D/"plan.json";pin=hashlib.sha256(plan.read_bytes()).hexdigest()
        self.assertEqual(pin,"22952052ffc278c5f0fef4f18fd085e3fe2ff48947a7b793a4cb5f3323a67f11")
        for name,digest,code in (("matching",pin,0),("mismatching",pin,1),("matching","0"*64,2)):
            r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"statistics_batch_receipt.py"),str(plan),str(D/(name+".json")),"--require-plan-sha256",digest],capture_output=True)
            self.assertEqual(r.returncode,code,r.stderr)
