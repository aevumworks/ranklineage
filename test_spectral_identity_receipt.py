import hashlib,json,math,subprocess,sys,unittest
from pathlib import Path
from spectral_identity_receipt import reference,review

class IdentityTest(unittest.TestCase):
    def test_formula(self):
        expected=reference([[1,2,3,4]],"full")[0]
        for a,b in zip(expected,[5,-1+1j,-1,-1-1j]):self.assertLess(abs(a-b),1e-12)
        self.assertEqual(len(reference([[1,2,3,4]],"real_half")[0]),3)
    def test_equal_energy_not_identity(self):
        plan={"shape":[1,4],"kind":"full","pixels":[[1,2,3,4]]}
        coeffs=[[ [z.real,z.imag] for z in reference(plan["pixels"],"full")[0] ]]
        self.assertTrue(review(plan,{"coefficients":coeffs})["matched"])
        neg=[[[-x,-y] for x,y in coeffs[0]]]
        r=review(plan,{"coefficients":neg});self.assertTrue(r["energy_matched"]);self.assertFalse(r["matched"])
    def test_cap(self):
        with self.assertRaises(ValueError):review({"shape":[65,1],"kind":"full","pixels":[[1]]*65},{"coefficients":[]})
    def test_native_file_cli(self):
        root=Path(__file__).resolve().parent
        plan=root/"spectral-identity-demo/plan.json"
        pin=hashlib.sha256(plan.read_bytes()).hexdigest()
        for name,code in (("actual.json",0),("shifted.json",1)):
            args=[sys.executable,"-S","-B",str(root/"spectral_identity_receipt.py"),str(plan),str(plan.parent/name),"--plan-sha256",pin]
            result=subprocess.run(args,text=True,capture_output=True)
            self.assertEqual(result.returncode,code)
            self.assertTrue(json.loads(result.stdout)["energy_matched"])
            self.assertEqual(subprocess.run(args[:-1]+["0"*64],capture_output=True).returncode,2)
