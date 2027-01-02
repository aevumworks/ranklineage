import unittest
import hashlib,json,subprocess,sys,tempfile
from pathlib import Path
from fractions import Fraction
from spectral_subspace_receipt import review

class SubspaceTests(unittest.TestCase):
    def test_exact_known_angle(self):
        p={"matrix":[[5,0],[0,1]],"cut":3,"guard":"1/2","k":1,
           "max_gram_row_sum":"1/1000","max_leakage_sq":"1/100"}
        self.assertTrue(review(p,{"values":[5],"vectors":[[1,0]]})["match"])
        candidate={"values":[5],"vectors":[["99/101","20/101"]]}
        r=review(p,candidate);self.assertFalse(r["match"])
        actual=Fraction(20,101)**2
        self.assertGreaterEqual(Fraction(r["leakage_sq_bound"]),actual)
        self.assertTrue(review(dict(p,max_leakage_sq="1/2"),candidate)["match"])

    def test_duplicate_and_wrong_rank(self):
        p={"matrix":[[5,0,0],[0,4,0],[0,0,1]],"cut":3,"guard":"1/2","k":2,
           "max_gram_row_sum":"1/1000","max_leakage_sq":"1/100"}
        self.assertEqual(review(p,{"values":[5,4],"vectors":[[1,0,0],[1,0,0]]})["status"],"gram_mismatch")
        self.assertEqual(review(p,{"values":[5,1],"vectors":[[1,0,0],[0,0,1]]})["status"],"rank_cut_mismatch")

    def test_actual_cli_pin_and_vector_receipt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);plan=root/"approved.json";delivered=root/"pairs.json"
            p={"matrix":[[5,0],[0,1]],"cut":3,"guard":"1/2","k":1,
               "max_gram_row_sum":"1/1000","max_leakage_sq":"1/100"}
            plan.write_text(json.dumps(p));pin=hashlib.sha256(plan.read_bytes()).hexdigest()
            delivered.write_text(json.dumps({"values":[5],"vectors":[[1,0]]}))
            cmd=[sys.executable,"-S","-B",str(Path(__file__).with_name("spectral_subspace_receipt.py")),str(plan),str(delivered),"--approved-sha256"]
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(cmd+["0"*64],capture_output=True).returncode,2)
            delivered.write_text(json.dumps({"values":[5],"vectors":[["99/101","20/101"]]}))
            before=delivered.read_bytes()
            self.assertEqual(subprocess.run(cmd+[pin],capture_output=True).returncode,1)
            self.assertEqual(delivered.read_bytes(),before)

    def test_non_diagonal_exact_eigenvector(self):
        p={"matrix":[[4,1],[1,4]],"cut":4,"guard":"1/4","k":1,"max_gram_row_sum":"1/10","max_leakage_sq":0}
        r=review(p,{"values":[5],"vectors":[["7/10","7/10"]]})
        self.assertTrue(r["match"])
        self.assertEqual(r["leakage_sq_bound"],"0")
        self.assertEqual(r["gram_row_sum"],"1/50")

if __name__=="__main__":unittest.main()
