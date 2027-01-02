import hashlib,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from spectral_energy_receipt import energy,review

class EnergyTest(unittest.TestCase):
    def test_same_spectrum_extent_different_parity(self):
        s=[[0,0,2]]
        self.assertEqual(energy(s,(1,4),"real_half"),4)
        self.assertEqual(energy(s,(1,5),"real_half"),8)
        self.assertEqual(energy([[1+2j,2+3j]],(1,2),"full"),18)
    def test_spatial_reference(self):
        plan={"shape":[1,4],"kind":"real_half","pixels":[[2,-2,2,-2]]}
        self.assertTrue(review(plan,{"coefficients":[[[0,0],[0,0],[4,0]]]})["matched"])
        self.assertFalse(review(plan,{"coefficients":[[[0,0],[0,0],[3,0]]]})["matched"])
    def test_bad_shape_and_nonfinite(self):
        for args in (([[0,1]],(1,6),"real_half"),([[float("inf")]],(1,1),"full"),([[1]],(1,1),"guess")):
            with self.assertRaises(ValueError):energy(*args)
    def test_actual_fixture_cli(self):
        root=Path(__file__).resolve().parent;plan=root/"spectral-energy-demo/plan.json"
        pin=hashlib.sha256(plan.read_bytes()).hexdigest()
        for filename,expected in (("actual.json",0),("wrong.json",1)):
            args=[sys.executable,"-S","-B",str(root/"spectral_energy_receipt.py"),str(plan),str(plan.parent/filename),"--plan-sha256",pin]
            self.assertEqual(subprocess.run(args,capture_output=True).returncode,expected)
            self.assertEqual(subprocess.run(args[:-1]+["0"*64],capture_output=True).returncode,2)
