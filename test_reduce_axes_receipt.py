import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from reduce_axes_receipt import expected,compare

class ReduceAxesTests(unittest.TestCase):
    def test_empty_and_missing_axis_policy(self):
        for axes in (None,[]):
            for keep in (False,True):
                self.assertEqual(expected([2,2],[1,2,3,4],axes,True,keep,"ReduceMean"),{"shape":[2,2],"values":["1","2","3","4"]})
                a=expected([2,2],[1,2,3,4],axes,False,keep,"ReduceMean")
                self.assertEqual(a,{"shape":[1,1] if keep else [],"values":["5/2"]})
    def test_explicit_and_negative_axes(self):
        for noop in (False,True):
            self.assertEqual(expected([2,2],[1,2,3,4],[0],noop,False,"ReduceSum"),{"shape":[2],"values":["4","6"]})
            self.assertEqual(expected([2,2],[1,2,3,4],[-1],noop,True,"ReduceMax"),{"shape":[2,1],"values":["2","4"]})
    def test_invalid_and_exact_policy(self):
        for axes in ([2],[-3],[0,-2],[True]):
            with self.assertRaises(ValueError):expected([2,2],[1,2,3,4],axes,False,False,"ReduceSum")
        p=dict(shape=[2,2],values=[1,2,3,4],axes=[],noop=True,keepdims=False,operation="ReduceMean")
        self.assertFalse(compare(p,{"shape":[],"values":["5/2"]})["matched"])
        with self.assertRaises(ValueError):compare(p,{"shape":[],"values":["1e9999"]})
    def test_cli_pin_exact(self):
        p=dict(shape=[2,2],values=[1,2,3,4],axes=[],noop=False,keepdims=False,operation="ReduceMean")
        with tempfile.TemporaryDirectory() as td:
            a=Path(td)/"plan.json";b=Path(td)/"got.json"
            a.write_text(json.dumps(p));b.write_text(json.dumps({"shape":[],"values":["5/2"]}))
            pin=hashlib.sha256(a.read_bytes()).hexdigest();tool=Path(__file__).with_name("reduce_axes_receipt.py")
            def run(digest):return subprocess.run([sys.executable,"-S","-B",str(tool),str(a),str(b),"--require-plan-sha256",digest],capture_output=True,text=True)
            self.assertEqual(run(pin).returncode,0)
            self.assertEqual(run("0"*64).returncode,2)
            b.write_text(json.dumps({"shape":[1],"values":["5/2"]}))
            self.assertEqual(run(pin).returncode,1)
