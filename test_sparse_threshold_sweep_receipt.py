import copy,hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from sparse_threshold_sweep_receipt import review
ROOT=Path(__file__).resolve().parent
S="a"*64
T=[float(x).hex() for x in (.25,.5,.75)]
P={"source_sha256":S,"labels":["positive"],"thresholds_hex":T,
   "rows":[{"id":"a","truth":[False],"scores_hex":[float(.5).hex()]},
           {"id":"b","truth":[True],"scores_hex":[float(.75).hex()]}]}
def obs():
    return [{"threshold_hex":t,"source_before_sha256":S,"source_after_sha256":S,
             "rows":[{"id":"a","prediction":[a]},{"id":"b","prediction":[b]}]}
            for t,a,b in zip(T,[True,False,False],[True,True,False])]

class ThresholdSweepTests(unittest.TestCase):
    def test_strict_boundary_and_best(self):
        r=review(P,obs())
        self.assertTrue(r["matched"])
        self.assertEqual(r["expected_f1"],dict(zip(T,["2/3","1","0"])))
        self.assertEqual(r["expected_best"],[T[1]])
        self.assertEqual(r["observed_best"],[T[1]])
        self.assertTrue(review(P,obs()[::-1])["matched"])

    def test_mutation_even_when_predictions_right(self):
        o=obs();o[0]["source_after_sha256"]="b"*64
        r=review(P,o)
        self.assertFalse(r["matched"])
        self.assertEqual(r["source_changed_thresholds"],[T[0]])
        self.assertEqual(r["wrong_prediction_rows"][T[0]],[])
        o=obs();o[1]["rows"][0]["prediction"]=[True]
        r=review(P,o)
        self.assertFalse(r["matched"])
        self.assertEqual(r["wrong_prediction_rows"][T[1]],["a"])
        self.assertEqual(r["observed_best"],sorted(T[:2]))

    def test_missing_duplicate_invalid(self):
        self.assertIsNone(review(P,obs()[:-1])["observed_best"])
        o=obs();o[0]["rows"].pop()
        self.assertEqual(review(P,o)["missing_prediction_rows"][T[0]],["b"])
        with self.assertRaises(ValueError):review(P,obs()+obs()[:1])
        p=copy.deepcopy(P);p["rows"][0]["scores_hex"]=["nan"]
        with self.assertRaises(ValueError):review(p,obs())

    def test_pinned_native(self):
        for suf,pin in (("18","24b863c13b1d65a7e738ba27f596a35bb973ecdb06462fba6faf2f0e611f88b7"),
                        ("191","5aa55ef926474e19905346594b187bde58807160b9d9381f541d6b6485dcff1e")):
            raw=(ROOT/f"sparse-threshold-{suf}-observed.json").read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw)
            for mode,w,m,b in (("reuse",96,144,48),("copy",0,0,0)):
                rows=[x for k,x in r["counts"].items() if k.endswith("/"+mode)]
                self.assertEqual(sum(x["calls"] for x in rows),180)
                self.assertEqual(sum(x["wrong_predictions"] for x in rows),w)
                self.assertEqual(sum(x["source_mutated"] for x in rows),m)
                self.assertEqual(sum(x["best_changed"] for x in rows),b)
            self.assertEqual(r["selected"][0]["actual_best"],[.25,.5,.75])
            self.assertEqual(r["selected"][1]["actual_best"],[.5])

    def test_cli(self):
        with tempfile.TemporaryDirectory(prefix="阈值 sweep ") as td:
            a,b=Path(td)/"计划.json",Path(td)/"结果.json"
            a.write_text(json.dumps(P),encoding="utf-8");pin=hashlib.sha256(a.read_bytes()).hexdigest()
            cmd=[sys.executable,"-S","-B",str(ROOT/"sparse_threshold_sweep_receipt.py"),str(a),str(b),"--plan-sha256"]
            b.write_text(json.dumps(obs()),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            b.write_text(json.dumps(obs()[:-1]),encoding="utf-8")
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
