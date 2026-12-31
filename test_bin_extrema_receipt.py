import unittest, hashlib, json, subprocess, sys, tempfile
from pathlib import Path
from bin_extrema_receipt import reference,review
class TestBins(unittest.TestCase):
    def setUp(self):
        self.plan=dict(edges=[[0,2,4]],points=[[0],[1],[2],[4],[5]],values=[None,-3,2,7,999],missing='propagate')
        self.actual=[dict(bin=[0],min=None,max=None),dict(bin=[1],min=2,max=7)]
    def test_bounds(self):
        rows,excluded=reference(self.plan)
        self.assertEqual([r['count'] for r in rows],[2,2]);self.assertEqual(excluded,1)
        self.assertTrue(review(self.plan,self.actual)['matched'])
    def test_policy(self):
        self.plan['missing']='omit'
        self.assertFalse(review(self.plan,self.actual)['matched'])
        self.actual[0].update(min=-3,max=-3)
        self.assertTrue(review(self.plan,self.actual)['matched'])
    def test_empty_and_all_missing(self):
        self.plan['points']=[[0]];self.plan['values']=[None]
        rows,_=reference(self.plan)
        self.assertEqual([r['count'] for r in rows],[1,0])
        self.assertEqual([r['min'] for r in rows],[None,None])
    def test_roster(self):
        with self.assertRaises(ValueError):review(self.plan,self.actual[::-1])
        with self.assertRaises(ValueError):review(self.plan,self.actual[:1])
        self.actual[0]['min']=-3
        self.assertFalse(review(self.plan,self.actual)['matched'])
    def test_cli_pin_and_status(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'plan.json';a=Path(d)/'actual.json'
            p.write_text(json.dumps(self.plan));a.write_text(json.dumps(self.actual))
            pin=hashlib.sha256(p.read_bytes()).hexdigest()
            cmd=[sys.executable,'-S','-B',str(Path(__file__).with_name('bin_extrema_receipt.py')),str(p),str(a),'--plan-sha256',pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            self.actual[0]['min']=-3;a.write_text(json.dumps(self.actual))
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            p.write_text('{}')
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
if __name__=='__main__':unittest.main()
