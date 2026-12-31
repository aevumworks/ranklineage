import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from percentage_error_receipt import evaluate

def rows(values):return [{"id":str(i),"value":str(v)} for i,v in enumerate(values)]
class PercentageErrorTests(unittest.TestCase):
    def test_exact_policies_and_reordered_rows(self):
        plan={"truth":rows([0,1,100,100]),"models":["A","B"],"metric":"wape_all","floor":"1"}
        observations=[{"model":"A","rows":rows([0,1,120,120])},{"model":"B","rows":list(reversed(rows([0,2,100,100])))}]
        r=evaluate(plan,observations)
        self.assertEqual(r["scores"]["A"],{"mape_nonzero":"2/15","mape_floor":"1/10","wape_all":"40/201"})
        self.assertEqual(r["scores"]["B"],{"mape_nonzero":"1/3","mape_floor":"1/4","wape_all":"1/201"})
        self.assertEqual(r["winners"],{"mape_nonzero":["A"],"mape_floor":["A"],"wape_all":["B"]})
        for invalid in (observations[:1],[observations[0],{"model":"B","rows":rows([0,2,100])}]):
            with self.assertRaises(ValueError):evaluate(plan,invalid)

    def test_zero_denominator_and_cli_pin(self):
        plan={"truth":rows([0,0]),"models":["A"],"metric":"wape_all","floor":"1"}
        obs=[{"model":"A","rows":rows([0,1])}]
        r=evaluate(plan,obs);self.assertFalse(r["selected_available"]);self.assertIsNone(r["scores"]["A"]["mape_nonzero"])
        self.assertEqual(r["scores"]["A"]["mape_floor"],"1/2")
        with tempfile.TemporaryDirectory(prefix="预测 ") as d:
            a,b=Path(d)/"plan.json",Path(d)/"obs.json";b.write_text(json.dumps(obs))
            cmd=[sys.executable,"-S","-B","percentage_error_receipt.py",str(a),str(b),"--require-plan-sha256"]
            for metric,code in (("wape_all",2),("mape_floor",0)):
                a.write_text(json.dumps(dict(plan,metric=metric)));pin=hashlib.sha256(a.read_bytes()).hexdigest()
                p=subprocess.run(cmd+[pin],capture_output=True);self.assertEqual(p.returncode,code,p.stderr)
                self.assertEqual(json.loads(p.stdout)["selected_metric"],metric)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)

if __name__=="__main__":unittest.main()
