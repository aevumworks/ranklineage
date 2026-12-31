import hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from graphical_objective_receipt import objectives,review

ROOT=Path(__file__).resolve().parent
PINS={
 "graphical-objective-180-observed.json":"5fa8bed4ff2a828c2214d09b4a0d8d4ba95a9c4fa8150d1bac583a0b00eeb167",
 "graphical-objective-191-observed.json":"c213d2bfb50102fa2f5a050039bce0a8a3f126cdc399b9f9a52e7995f1461336",
}
I=[[1,0],[0,1]]

class GraphicalObjectiveTests(unittest.TestCase):
    def test_known_trace_logdet_and_penalty(self):
        p=[[2,1],[1,2]]
        v=objectives(I,p,0.5)
        self.assertAlmostEqual(v["penalized"],5-math.log(3))
        self.assertAlmostEqual(v["gaussian_nll2"]-v["penalized"],2*math.log(2*math.pi))
        self.assertAlmostEqual(v["legacy_shifted"]-v["penalized"],4*math.log(2*math.pi))
        self.assertTrue(review(I,p,0.5,v["penalized"],"penalized")["matched"])
        self.assertFalse(review(I,p,0.5,v["legacy_shifted"],"penalized")["matched"])
        self.assertEqual(review(I,p,0.5,v["legacy_shifted"],"penalized")["matching_conventions"],["legacy_shifted"])
    def test_rejects_invalid_evidence(self):
        for bad in ([[1,2],[2,1]],[[1,1],[0,1]],[[float("nan"),0],[0,1]],[[1]]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):
                objectives(I,bad,0)
        with self.assertRaises(ValueError):
            objectives(I,I,-1)
        with self.assertRaises(ValueError):
            review(I,I,0,2,"unknown")
    def test_pinned_native_controls(self):
        for file,pin in PINS.items():
            raw=(ROOT/file).read_bytes();self.assertEqual(hashlib.sha256(raw).hexdigest(),pin)
            r=json.loads(raw)
            self.assertEqual(sum(v["calls"] for v in r["counts"].values()),288)
            self.assertTrue(all(v["legacy_matches"]==v["independent_oracle_matches"]==v["calls"]
                                and v["penalized_matches"]==v["gaussian_matches"]==0 for v in r["counts"].values()))
            for e in r["examples"]:
                n=e["dimension"];i=[[int(a==b) for b in range(n)] for a in range(n)]
                self.assertTrue(review(i,i,0,e["reported"],"legacy_shifted")["matched"])
                self.assertFalse(review(i,i,0,e["reported"],"penalized")["matched"])
    def test_cli_pin_and_convention(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"批准 方案.json";o=Path(d)/"实际 结果.json"
            raw=json.dumps(dict(empirical=I,alpha=0,convention="penalized",atol=1e-8)).encode()
            p.write_bytes(raw);o.write_text(json.dumps(dict(precision=I,cost=2)),encoding="utf8")
            cmd=[sys.executable,"-S","-B",str(ROOT/"graphical_objective_receipt.py"),str(p),str(o),"--plan-sha256",hashlib.sha256(raw).hexdigest()]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            o.write_text(json.dumps(dict(precision=I,cost=objectives(I,I,0)["legacy_shifted"])),encoding="utf8")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_bytes(raw+b" ")
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
