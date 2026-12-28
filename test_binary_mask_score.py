import hashlib
import json
import unittest
import subprocess
import sys
from pathlib import Path
from binary_mask_score import review,score
from strict_binary_rle import intervals,iter_intervals

def raw(kind,data):
    return json.dumps({"schema":f"ranklineage.binary-mask-{kind}.v1","rows":data}).encode()

def row(ident,rle,h=2,w=3):
    return {"id":ident,"height":h,"width":w,"rle":rle}

def sha(data):return hashlib.sha256(data).hexdigest()

class ScoreTest(unittest.TestCase):
    def test_exhaustive_tiny_masks(self):
        for a in range(16):
            for b in range(16):
                truth={i for i in range(4) if a>>i&1}
                pred={i for i in range(4) if b>>i&1}
                result=score([(i,i+1) for i in sorted(truth)],[(i,i+1) for i in sorted(pred)],4)
                tp=len(truth&pred);union=len(truth|pred)
                expected=10 if not union else sum(20*tp>k*union for k in range(10,20))
                self.assertEqual((result["tp"],result["union"],result["score_tenths"]),(tp,union,expected))
    def test_adjacency_and_large_sparse(self):
        self.assertEqual(score(intervals("1 2 3 2",2,3),intervals("1 4",2,3),6)["score_tenths"],10)
        self.assertEqual(score(intervals("16000000 1",4000,4000),intervals("16000000 1",4000,4000),16000000)["tn"],15999999)
        self.assertEqual(score([(0,9)],[],10)["score_tenths"],0)
    def test_identity_join(self):
        a=raw("truth",[row("a","1 2"),row("b","5 2")])
        good=raw("prediction",[row("b","5 2"),row("a","1 2")])
        bad=raw("prediction",[row("a","5 2"),row("b","1 2")])
        self.assertEqual(review(a,good,sha(a))["mean_score_exact"],{"numerator":20,"denominator":20})
        self.assertEqual(review(a,bad,sha(a))["mean_score_exact"],{"numerator":0,"denominator":20})
    def test_invalid_rosters_no_score(self):
        a=raw("truth",[row("a","1 1"),row("b","6 1")])
        for data in ([row("a","1 1")],[row("a","1 1"),row("a","6 1")],
                     [row("a","1 1"),row("c","6 1")],[row("a","1 1",3,2),row("b","6 1")],
                     [row("a","1 1 4"),row("b","6 1")],[row("a","1 1"),row("b","6 2")]):
            with self.assertRaises(ValueError):review(a,raw("prediction",data),sha(a))
        b=raw("prediction",[row("a","1 1"),row("b","6 1")])
        with self.assertRaises(ValueError):review(a,b,"0"*64)
        with self.assertRaises(ValueError):review(a,b,sha(a),"0"*64)
    def test_stream_drain_rejects_trailing_invalid_runs(self):
        for a,b in (("1 1 6 2",""),("", "1 1 6 2"),("1 1","1 1 6 2"),("1 1 6 2","1 1"),
                    ("1 1 4","1 1"),("","1")):
            with self.subTest(a=a,b=b),self.assertRaises(ValueError):
                score(iter_intervals(a,2,3),iter_intervals(b,2,3),6)
        a=raw("truth",[row("a","1 1"),row("b","6 2")])
        b=raw("prediction",[row("a","1 1"),row("b","")])
        with self.assertRaises(ValueError):review(a,b,sha(a))
    def test_documented_cli_pin_and_reordered_rows(self):
        root=Path(__file__).resolve().parent
        args=[sys.executable,"-S","-B",str(root/"binary_mask_score.py"),
              str(root/"examples/mask-truth.json")]
        pin_args=["--require-reference-sha256","541da3b19e5cd441c71799ae3321c8c4ee9dd3aef8e035be6a95442afdd94259"]
        for file,expected in (("mask-prediction.json",30),("mask-swapped-prediction.json",10)):
            r=subprocess.run(args+[str(root/"examples"/file)]+pin_args,capture_output=True,timeout=30)
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertEqual(json.loads(r.stdout)["mean_score_exact"],{"numerator":expected,"denominator":30})
    def test_duplicate_json_member_refused(self):
        a=raw("truth",[row("a","1 1")])
        b=b'{"schema":"ranklineage.binary-mask-prediction.v1","rows":[{"id":"a","height":2,"height":3,"width":3,"rle":"1 1"}]}'
        with self.assertRaises(ValueError):review(a,b,sha(a))

if __name__=="__main__":unittest.main()
