import hashlib,json,math,subprocess,sys,tempfile,unittest
from pathlib import Path
from manders_overlap_receipt import reference,review

class MandersTests(unittest.TestCase):
    def setUp(self):self.plan={'first':[3,4,250],'second':[4,3,0],'mask':[True,True,False],'absolute_tolerance_hex':(1e-12).hex()}
    def test_exact_square_and_mask_scale_invariance(self):
        r,_=reference(self.plan);self.assertEqual((r['dot'],r['first_energy'],r['second_energy'],r['squared']),(24,25,25,'576/625'))
        self.assertEqual(r['overlap'],0.96)
        scale={**self.plan,'first':[300,400,0],'second':[8,6,200]}
        self.assertEqual(reference(scale)[0]['squared'],'576/625')
    def test_numeric_verdicts_distinguish_outside_and_wrong_inside(self):
        for x,state in ((0.96,'matched'),(0.2,'different'),(1.1,'outside'),(None,'nonfinite')):
            r=review(self.plan,{'overlap_hex':x.hex() if x is not None else None});self.assertEqual(r['status'],state);self.assertEqual(r['matched'],state=='matched')
        same={**self.plan,'second':self.plan['first']}
        r=review(same,{'overlap_hex':math.nextafter(1.,math.inf).hex()})
        self.assertTrue(r['matched']);self.assertTrue(r['outside_unit_interval'])
    def test_reject_invalid_or_zero_energy(self):
        for update in ({'first':[True,4,250]},{'second':[0,0,1]},{'mask':[1,1,0]},{'first':[3,4]},{'absolute_tolerance_hex':(0.1).hex()}):
            with self.assertRaises(ValueError):reference({**self.plan,**update})
    def test_cli_approved_pin_and_unmodified_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'approved.json';a=Path(d)/'actual.json';p.write_text(json.dumps(self.plan));pin=hashlib.sha256(p.read_bytes()).hexdigest()
            for value,digest,code in ((0.96,pin,0),(0.2,pin,1),(0.96,'0'*64,2)):
                a.write_text(json.dumps({'overlap_hex':value.hex()}));before=(p.read_bytes(),a.read_bytes())
                r=subprocess.run([sys.executable,'-S','-B','manders_overlap_receipt.py',str(p),str(a),'--plan-sha256',digest],capture_output=True)
                self.assertEqual(r.returncode,code,r.stderr);self.assertEqual(before,(p.read_bytes(),a.read_bytes()))
