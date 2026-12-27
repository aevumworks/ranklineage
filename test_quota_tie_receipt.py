import itertools
import json
from pathlib import Path
import random
import subprocess
import sys
import tempfile
import unittest
from quota_tie_receipt import compare


def row(id_,a,b,ac,bc):
    return {"id":id_,"a_confidence":a,"b_confidence":b,"a_correct":ac,"b_correct":bc}


class QuotaTests(unittest.TestCase):
    def test_independent_extrema_not_joint(self):
        rows=[row("a","1","1",True,True),row("b","1","1",False,False)]
        r=compare(rows,1)
        self.assertEqual(r["independent_gap_correct_bounds"],[-1,1])
        self.assertFalse(r["joint_extrema_asserted"])
        self.assertEqual(compare(rows,1,shared_exact=True)["exact_common_priority"]["gap_correct_bounds"],[0,0])
        for order in (["a","b"],["b","a"]):
            self.assertEqual(compare(rows,1,order)["shared_priority"]["winner"],"tie")

    def test_independent_brute_force_and_shared_order(self):
        rng=random.Random(21)
        for _ in range(25):
            rs=[row(str(i),rng.choice(["0","1/2","1"]),rng.choice(["0","1/2","1"]),
                    bool(rng.randrange(2)),bool(rng.randrange(2))) for i in range(4)]
            for quota in (1,2,3,4):
                a=[];b=[]
                for perm in itertools.permutations(rs):
                    counts=[sum(r[key+"_correct"] for r in sorted(perm,key=lambda t:float(t[key+"_confidence"].replace("1/2","0.5")),reverse=True)[:quota]) for key in ("a","b")]
                    report=compare(rs,quota,[r["id"] for r in perm])
                    self.assertEqual([report["a"]["chosen_correct"],report["b"]["chosen_correct"]],counts)
                    a.append(counts[0]);b.append(counts[1])
                result=compare(rs,quota)
                self.assertEqual(result["independent_gap_correct_bounds"],[min(a)-max(b),max(a)-min(b)])
                self.assertEqual(result["a"]["min_correct"],min(a));self.assertEqual(result["b"]["max_correct"],max(b))
                self.assertEqual(compare(list(reversed(rs)),quota),result)
                common=compare(rs,quota,shared_exact=True)["exact_common_priority"]
                gaps=[x-y for x,y in zip(a,b)]
                self.assertEqual(common["gap_correct_bounds"],[min(gaps),max(gaps)])
                self.assertEqual(common["opposite_strict_winners_attainable"],min(gaps)<0<max(gaps))

    def test_six_row_common_priority_exhaustive_and_budget(self):
        rng=random.Random(27)
        for _ in range(20):
            rows=[row(str(i),rng.choice(["0","1/2","1"]),rng.choice(["0","1/2","1"]),
                      bool(rng.randrange(2)),bool(rng.randrange(2))) for i in range(6)]
            for quota in (2,3,5):
                gaps=[]
                for perm in itertools.permutations(rows):
                    a,b=(sum(r[key+"_correct"] for r in sorted(perm,key=lambda t:float(t[key+"_confidence"].replace("1/2","0.5")),reverse=True)[:quota]) for key in ("a","b"))
                    gaps.append(a-b)
                report=compare(rows,quota,shared_exact=True)
                self.assertEqual(report["exact_common_priority"]["gap_correct_bounds"],[min(gaps),max(gaps)])
        rows=[row(str(i),"1","1",bool(i%2),bool(i%2)) for i in range(129)]
        self.assertEqual(compare(rows,1)["independent_gap_correct_bounds"],[-1,1])
        with self.assertRaises(ValueError):compare(rows,1,shared_exact=True)

    def test_cli_and_invalid_order(self):
        rows=[row("private-1","1","1",True,False),row("private-2","1","1",False,True)]
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"rows.json";o=Path(tmp)/"order.json"
            p.write_text(json.dumps(rows),encoding="utf8");before=p.read_bytes()
            args=[sys.executable,"-S","-B","quota_tie_receipt.py",str(p),"--quota","1","--tie-order",str(o),"--shared-exact"]
            o.write_text(json.dumps(["private-1","private-2"]),encoding="utf8")
            proc=subprocess.run(args,capture_output=True,timeout=10)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertEqual(json.loads(proc.stdout)["shared_priority"]["winner"],"a")
            self.assertEqual(json.loads(proc.stdout)["exact_common_priority"]["gap_correct_bounds"],[-1,1])
            self.assertNotIn(b"private-",proc.stdout);self.assertEqual(p.read_bytes(),before)
            for order in (["private-1"],["private-1","private-1"],["private-1","unknown"]):
                o.write_text(json.dumps(order),encoding="utf8")
                proc=subprocess.run(args,capture_output=True,timeout=10)
                self.assertEqual(proc.returncode,2);self.assertEqual(proc.stdout,b"")
        for quota in (0,True,3):
            with self.assertRaises(ValueError):compare(rows,quota)
