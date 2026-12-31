import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
import unittest
from parameter_grid_file_review import compare

class ParameterGridFileTests(unittest.TestCase):
    def setUp(self):
        self.plan={"grid":[{"a":[0,1]},{"b":[3]}],"queries":[{"id":"last","index":-1},{"id":"invalid","index":-4},{"id":"first","index":0}]}
        self.correct=[{"id":"last","status":"returned","value":{"b":3}},{"id":"invalid","status":"out-of-range","value":None},{"id":"first","status":"returned","value":{"a":0}}]
    def test_exact_and_wrong_rosters(self):
        self.assertTrue(compare(self.plan,self.correct[::-1])["accepted"])
        wrong=[dict(r) for r in self.correct];wrong[0]["value"]={"a":1}
        wrong[1]["status"]="returned";wrong[1]["value"]={"a":0}
        self.assertEqual(compare(self.plan,wrong)["changed_ids"],["invalid","last"])
        self.assertEqual(compare(self.plan,self.correct[:-1])["missing_ids"],["first"])
        with self.assertRaises(ValueError):compare(self.plan,self.correct+self.correct[:1])
    def test_large_grid(self):
        grid={f"k{i:02}":[0,1,2] for i in range(30)}
        plan={"grid":grid,"queries":[{"id":"last","index":-1},{"id":"bad","index":-3**30-1}]}
        out=[{"id":"last","status":"returned","value":{k:2 for k in grid}},{"id":"bad","status":"out-of-range","value":None}]
        r=compare(plan,out);self.assertTrue(r["accepted"]);self.assertEqual(r["grid_size"],3**30)
    def test_cli_pin_and_read_only(self):
        with tempfile.TemporaryDirectory() as d:
            a=Path(d)/"计划 文件.json";b=Path(d)/"结果.json";raw=json.dumps(self.plan).encode()
            a.write_bytes(raw);pin=hashlib.sha256(raw).hexdigest()
            b.write_text(json.dumps(self.correct))
            script=Path(__file__).parent/"parameter_grid_file_review.py"
            cmd=[sys.executable,"-S","-B",str(script),str(a),str(b),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,0)
            b.write_text(json.dumps(self.correct[:-1]));self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,1)
            cmd[-1]="0"*64;self.assertEqual(subprocess.run(cmd,capture_output=True).returncode,2)
            self.assertEqual(a.read_bytes(),raw)
