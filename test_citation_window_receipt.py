import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from citation_window_receipt import reference,review
class CitationTests(unittest.TestCase):
    def setUp(self):self.plan={'times':{'prior':2019,'focal':2020,'early':2021,'late':2030,'same':2020},'edges':[['focal','prior'],['early','focal'],['late','prior'],['same','prior']],'focal':'focal','cutoff':2023,'include_same_time':False}
    def test_explicit_temporal_denominator(self):
        r,score=reference(self.plan);self.assertEqual(score,Fraction(1));self.assertEqual(r['excluded'],['late','same']);self.assertEqual(r['categories']['focal_only'],['early'])
        r,score=reference({**self.plan,'include_same_time':True});self.assertEqual(score,Fraction(1,2));self.assertEqual(r['categories']['prior_only'],['same'])
        self.assertFalse(review(self.plan,{'score':'0.50'})['matched'])
    def test_cutoff_and_undefined(self):
        self.assertEqual(reference({**self.plan,'cutoff':2020})[1],None);self.assertTrue(review({**self.plan,'cutoff':2020},{'score':None})['matched'])
        self.assertEqual(reference({**self.plan,'cutoff':2030})[1],Fraction(1,2))
        edges=self.plan['edges']+[['early','prior']];self.assertEqual(reference({**self.plan,'edges':edges})[1],Fraction(-1))
        with self.assertRaises(ValueError):reference({**self.plan,'edges':edges+[edges[0]]})
    def test_cli_pin_and_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';a=Path(d)/'actual.json';p.write_text(json.dumps(self.plan));pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for value,h,code in (('1.00',pin,0),('0.50',pin,1),('1.00','0'*64,2)):
                a.write_text(json.dumps({'score':value}));before=(p.read_bytes(),a.read_bytes());r=subprocess.run([sys.executable,'-S','-B','citation_window_receipt.py',str(p),str(a),'--plan-sha256',h],capture_output=True);self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
