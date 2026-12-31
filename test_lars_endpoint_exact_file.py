import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from lars_endpoint_file_review import review

class ExactFileTests(unittest.TestCase):
    def test_cli_and_controls(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan=Path(tmp)/"批准 设计.json";obs=Path(tmp)/"实际 预测.json"
            rows=[{"id":str(i),"features":[1],"target":2} for i in range(3)]
            base={"rows":rows,"fit_intercept":False,"tolerance":1e-8}
            plan.write_bytes(json.dumps(base).encode())
            pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            correct=[{"id":str(i),"prediction":2} for i in range(3)]
            wrong=[{"id":str(i),"prediction":float(i+1)} for i in range(3)]
            command=[sys.executable,"-S","-B",str(Path(__file__).with_name("lars_endpoint_file_review.py")),
                     str(plan),str(obs),"--plan-sha256",pin,"--engine","exact"]
            for cand,code in ((correct,0),(wrong,1),(correct[:2],1), (list(reversed(correct)),1),(correct+[correct[0]],2)):
                obs.write_bytes(json.dumps(cand).encode());before=obs.read_bytes()
                q=subprocess.run(command,capture_output=True,timeout=10)
                self.assertEqual(q.returncode,code,q.stderr)
                r=json.loads(q.stdout)
                if cand==wrong:
                    self.assertTrue(r["numerical_review"]["normal_equation_accepted"])
                    self.assertFalse(r["numerical_review"]["prediction_accepted"])
                self.assertEqual(before,obs.read_bytes())
                self.assertEqual(pin,hashlib.sha256(plan.read_bytes()).hexdigest())
            obs.write_bytes(json.dumps(correct).encode())
            self.assertEqual(review(plan,obs,"0"*64,engine="exact")["status"],"unavailable")
            for patch in ({"fit_intercept":True},{"rows":[]},{"tolerance":0}):
                plan.write_bytes(json.dumps(dict(base,**patch)).encode())
                self.assertEqual(review(plan,obs,hashlib.sha256(plan.read_bytes()).hexdigest(),engine="exact")["status"],"unavailable")

    def test_no_install_trial(self):
        from try_lars_exact_delivery import main
        r=main()
        self.assertTrue(r["files_unchanged"])
        self.assertEqual(r["native_model_fits"],0)
        self.assertEqual([x["exit"] for x in r["cases"]],[0,1,1,1,2,2,2,0])
        self.assertTrue(r["cases"][1]["normal_equation_accepted"])
        self.assertFalse(r["cases"][1]["prediction_accepted"])


if __name__=="__main__":unittest.main()
