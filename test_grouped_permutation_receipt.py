import collections,hashlib,json,itertools,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from grouped_permutation_receipt import audit,p_value
ROOT=Path(__file__).resolve().parent
class GroupPermutationTest(unittest.TestCase):
    def test_exhaustive_label_exchangeability(self):
        g=[0,0,1,1];y=[0,1,1,1];count=valid=0
        for candidate in itertools.product((0,1),repeat=4):
            expected=sum(candidate[:2])==1 and sum(candidate[2:])==2
            a=audit(g,y,[list(candidate)])
            self.assertEqual(a["match"],expected)
            count+=1;valid+=expected
        self.assertEqual((count,valid),(16,2))
    def test_native_capture_and_pvalues(self):
        capture=json.loads((ROOT/"grouped-permutation-observed.json").read_text())
        seen=set();totals=collections.defaultdict(lambda:[0,0])
        for case in capture["cases"]:
            key=case["case"],case["seed"],case["routing"];self.assertNotIn(key,seen);seen.add(key)
            result=audit(case["groups"],case["labels"],case["shuffles"])
            self.assertEqual(result["invalid_permutations"],case["invalid"])
            self.assertTrue(all(r["global_match"] for r in result["rows"]))
            self.assertEqual(case["group_argument_present"],[not key[2]]*19)
            self.assertEqual(p_value(case["observed"],case["null_scores"]),Fraction(case["p_value"]))
            a=totals[(key[0],key[2])];a[0]+=len(case["shuffles"]);a[1]+=case["invalid"]
            if key[0]=="constant":self.assertEqual(case["p_value"],"1/20" if key[2] else "1")
        self.assertEqual(seen,set(itertools.product(("constant","mixed"),range(4),(False,True))))
        self.assertEqual(dict(totals),{("constant",False):[76,0],("constant",True):[76,76],("mixed",False):[76,0],("mixed",True):[76,71]})
    def test_cli_pinned_roster(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/"plan.json";o=Path(td)/"record.json"
            p.write_text(json.dumps({"groups":[0,0,1,1],"labels":[0,0,1,1]}),encoding="utf8")
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for y,code in [([[0,0,1,1]],0),([[0,1,0,1]],1),([[0,1]],2)]:
                o.write_text(json.dumps(y),encoding="utf8");before=o.read_bytes()
                for approval,expected in ((pin,code),("0"*64,2)):
                    r=subprocess.run([sys.executable,"-S","-B",str(ROOT/"grouped_permutation_receipt.py"),str(p),str(o),"--require-plan-sha256",approval],capture_output=True,timeout=6)
                    self.assertEqual(r.returncode,expected,r.stderr)
                    self.assertEqual(o.read_bytes(),before)
