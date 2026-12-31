import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from lars_endpoint_file_review import review

class FileEndpointTests(unittest.TestCase):
    def test_outcomes(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan=Path(tmp)/"批准 设计.json"; obs=Path(tmp)/"观察.json"
            rows=[{"id":str(i),"features":[i],"target":2*i+1} for i in range(4)]
            source={"rows":rows,"fit_intercept":True,"tolerance":1e-8}
            p=[{"id":str(i),"prediction":2*i+1} for i in range(4)]
            plan.write_bytes(json.dumps(source).encode())
            pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            for candidate,status in ((p,"match"),([dict(p[0],prediction=2),*p[1:]],"different"),
                                     (p[:2],"different"),(list(reversed(p)),"different"),
                                     (p+[p[0]],"unavailable"),([dict(p[0],prediction=True),*p[1:]],"unavailable")):
                obs.write_bytes(json.dumps(candidate).encode())
                before=obs.read_bytes()
                self.assertEqual(review(plan,obs,pin)["status"],status)
                self.assertEqual(obs.read_bytes(),before)
                self.assertEqual(hashlib.sha256(plan.read_bytes()).hexdigest(),pin)
            self.assertEqual(review(plan,obs,"0"*64),{"status":"unavailable"})
            obs.write_bytes(json.dumps(p).encode())
            source["rows"]=[dict(r,features=[1]) for r in rows]
            plan.write_bytes(json.dumps(source).encode())
            self.assertEqual(review(plan,obs,hashlib.sha256(plan.read_bytes()).hexdigest()),{"status":"unavailable"})

if __name__=="__main__":
    unittest.main()
