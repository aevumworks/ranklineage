import hashlib,json,subprocess,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
from latency_report_receipt import reference,review
class LatencyTests(unittest.TestCase):
    def setUp(self):
        self.plan={'latencies_ns':[10_000_000,30_000_000],'batch_size':1}
        self.actual={'test_times':2,'average_latency_ms':'20.00','latency_variance':'100.00','latency_90_percentile':'28.00','latency_95_percentile':'29.00','latency_99_percentile':'29.80','QPS':'50.00'}
    def test_exact_units_and_variance(self):
        r=reference(self.plan);self.assertEqual(r['latency_variance'],100);self.assertEqual(r['latency_99_percentile'],Fraction(149,5))
        self.assertTrue(review(self.plan,self.actual)['matched'])
        bad=review(self.plan,{**self.actual,'latency_variance':'0.10'});self.assertFalse(bad['matched']);self.assertEqual([k for k,v in bad['fields'].items() if not v['matched']],['latency_variance'])
        self.assertFalse(review(self.plan,{**self.actual,'test_times':1})['count_matches'])
    def test_single_constant_and_scaling(self):
        a=reference({'latencies_ns':[1_000_000],'batch_size':2});self.assertEqual(a['latency_variance'],0);self.assertEqual(a['QPS'],2000)
        base=reference(self.plan);scaled=reference({'latencies_ns':[x*10 for x in self.plan['latencies_ns']],'batch_size':1})
        self.assertEqual(scaled['latency_variance'],base['latency_variance']*100);self.assertEqual(scaled['average_latency_ms'],base['average_latency_ms']*10);self.assertEqual(scaled['QPS'],base['QPS']/10)
    def test_rounding_and_invalid_capture(self):
        with self.assertRaises(ValueError):review(self.plan,{**self.actual,'latency_variance':'1e2'})
        with self.assertRaises(ValueError):reference({'latencies_ns':[0],'batch_size':1})
        with self.assertRaises(ValueError):reference({'latencies_ns':[True],'batch_size':1})
        self.assertFalse(review(self.plan,{**self.actual,'QPS':'50.01'})['matched'])
    def test_cli_read_only_and_plan_pin(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';a=Path(d)/'actual.json';p.write_text(json.dumps(self.plan));pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for obs,digest,code in ((self.actual,pin,0),({**self.actual,'latency_variance':'0.10'},pin,1),(self.actual,'0'*64,2)):
                a.write_text(json.dumps(obs));before=(p.read_bytes(),a.read_bytes());r=subprocess.run([sys.executable,'-S','-B','latency_report_receipt.py',str(p),str(a),'--plan-sha256',digest],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
