import hashlib,json,unittest,subprocess,sys,tempfile
from pathlib import Path
from unit_invariance_receipt import compare

def enc(v):return json.dumps(v,sort_keys=True).encode()
def rows(items):return [{"id":k,"prediction_hex":float(v).hex()} for k,v in items]
def plan():return {"expected_rank":2,"absolute_tolerance_hex":(0.125).hex(),"predictions":rows([("a",2),("b",3)])}
def review(p,a):
    raw=enc(p);return compare(raw,enc(a),hashlib.sha256(raw).hexdigest())

class UnitTests(unittest.TestCase):
    def test_order_and_exact_threshold(self):
        self.assertTrue(review(plan(),{"rank":2,"predictions":rows([("b",3),("a",2.125)])})["matched"])
        self.assertEqual(review(plan(),{"rank":2,"predictions":rows([("b",3),("a",2.25)])})["changed_ids"],["a"])
    def test_rank_separate_from_values(self):
        r=review(plan(),{"rank":1,"predictions":plan()["predictions"]})
        self.assertFalse(r["matched"]);self.assertFalse(r["rank_matches"]);self.assertEqual(r["changed_ids"],[])
    def test_missing_extra_and_duplicates(self):
        r=review(plan(),{"rank":2,"predictions":rows([("b",3),("b",3),("c",2)])})
        self.assertEqual((r["missing_ids"],r["extra_ids"],r["duplicate_occurrences"]),(["a"],["c"],1))
    def test_invalid_approval(self):
        raw=enc(plan())
        with self.assertRaises(ValueError):compare(raw,b"{}","0"*64)
        p=plan();p["predictions"]+=p["predictions"][:1]
        with self.assertRaises(ValueError):review(p,{"rank":2,"predictions":rows([("a",2)])})
        p=plan();p["absolute_tolerance_hex"]="nan"
        with self.assertRaises(ValueError):review(p,{"rank":2,"predictions":rows([("a",2)])})
    def test_cli_explicit_pin_and_readonly(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=(Path(d)/v for v in ("approved.json","observed.json"))
            raw=enc(plan());a.write_bytes(raw)
            good=enc({"rank":2,"predictions":plan()["predictions"]});b.write_bytes(good)
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("unit_invariance_receipt.py")),str(a),str(b),"--plan-sha256"]
            pin=hashlib.sha256(raw).hexdigest()
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            bad=enc({"rank":1,"predictions":plan()["predictions"]});b.write_bytes(bad)
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),raw);self.assertEqual(b.read_bytes(),bad)

if __name__=="__main__":unittest.main()
