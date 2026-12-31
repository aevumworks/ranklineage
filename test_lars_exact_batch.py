import hashlib
import json
from pathlib import Path
import tempfile
import subprocess
import sys
import unittest
from unittest.mock import patch

from lars_endpoint_file_review import review,review_exact_batch

class ExactBatchTests(unittest.TestCase):
    def test_single_and_batch_receipts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            plan=root/"approved.json"
            data={"rows":[{"id":str(i),"features":[1],"target":2} for i in range(3)],
                  "fit_intercept":False,"tolerance":1e-8}
            plan.write_bytes(json.dumps(data).encode());pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            correct=[{"id":str(i),"prediction":2} for i in range(3)]
            variants=[correct,[{"id":str(i),"prediction":i+1} for i in range(3)],
                      correct[:2],list(reversed(correct)),correct+[correct[0]]]
            paths=[]
            for i,v in enumerate(variants):
                p=root/f"{i}.json";p.write_bytes(json.dumps(v).encode());paths.append(p)
            paths.append(root/"missing.json")
            expected=[review(plan,p,pin,engine="exact") for p in paths]
            before=[p.read_bytes() for p in paths[:-1]]
            from lars_endpoint_exact import solve
            with patch("lars_endpoint_exact.solve",wraps=solve) as mocked:
                actual=review_exact_batch(plan,paths,pin)
                self.assertEqual(mocked.call_count,1)
            self.assertEqual(actual,{"status":"unavailable","results":expected})
            self.assertEqual(review_exact_batch(plan,paths[:4],pin)["status"],"different")
            self.assertEqual(review_exact_batch(plan,paths[:1],pin)["status"],"match")
            cli=subprocess.run([sys.executable,"-S","-B",str(Path(__file__).with_name("lars_endpoint_file_review.py")),
                       str(plan),*[str(p) for p in paths[:2]],"--plan-sha256",pin,"--engine","exact"],
                       capture_output=True,timeout=10)
            self.assertEqual(cli.returncode,1,cli.stderr)
            self.assertEqual(json.loads(cli.stdout),review_exact_batch(plan,paths[:2],pin))
            self.assertEqual(review_exact_batch(plan,paths,"0"*64),{"status":"unavailable","results":[]})
            self.assertEqual(review_exact_batch(plan,paths*100,pin),{"status":"unavailable","results":[]})
            self.assertEqual([p.read_bytes() for p in paths[:-1]],before)
            self.assertEqual(hashlib.sha256(plan.read_bytes()).hexdigest(),pin)
            plan.write_bytes(json.dumps(dict(data,tolerance=1e-7)).encode())
            self.assertEqual(review_exact_batch(plan,paths,pin),{"status":"unavailable","results":[]})

if __name__=="__main__":unittest.main()
