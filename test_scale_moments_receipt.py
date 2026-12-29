import math,unittest
from scale_moments_receipt import reference,classify,MAX_COUNT
class ScaleMomentsTests(unittest.TestCase):
    def test_exact_scale_and_translation(self):
        base=[-3.0,-1.0,1.0,3.0]
        r=reference(base)
        self.assertAlmostEqual(r["skew"],0.0)
        self.assertAlmostEqual(r["kurtosis"],-1.36)
        self.assertEqual(r["zscore"],[-math.sqrt(9/5),-math.sqrt(1/5),math.sqrt(1/5),math.sqrt(9/5)])
        for exp in (-1000,-700,-530,0,530,700,1000):
            self.assertEqual(reference([math.ldexp(v,exp) for v in base]),r)
        self.assertEqual(reference([v+16 for v in base]),r)
        asymmetric=reference([0.0,0.0,1.0,8.0])
        neg=reference([-0.0,-0.0,-1.0,-8.0])
        self.assertEqual(neg["skew"],-asymmetric["skew"])
        self.assertEqual(neg["kurtosis"],asymmetric["kurtosis"])
    def test_no_silent_undefined_or_nonfinite_acceptance(self):
        for values in ([0.0,0.0],[float("nan"),0.0],[float("inf"),0.0],[1,2],[True,False],
                       [0.0]*(MAX_COUNT+1)):
            with self.assertRaises(ValueError):reference(values)
        self.assertEqual(classify(float("nan"),0.0),"nonfinite")
        self.assertEqual(classify([0.0],[-1.0,1.0]),"shape")
        self.assertEqual(classify([0.0,0.0],[-1.0,1.0]),"different")
        self.assertEqual(classify([0.0,1.0e-13],[0.0,0.0]),"matched")
        with self.assertRaises(ValueError):classify(0.0,0.0,float("inf"))

    def test_pinned_binary64_input_and_capture(self):
        import hashlib,json
        from scale_moments_receipt import compare
        vals=[-1.0,1.0]
        plan=json.dumps({"values_hex":[v.hex() for v in vals],"absolute_tolerance_hex":(1e-12).hex()}).encode()
        pin=hashlib.sha256(plan).hexdigest()
        expected=reference(vals)
        capture={"zscore":[v.hex() for v in expected["zscore"]],
                 "skew":expected["skew"].hex(),"kurtosis":expected["kurtosis"].hex()}
        self.assertTrue(compare(plan,json.dumps(capture).encode(),pin)["matched"])
        capture["zscore"]=[0.0.hex(),0.0.hex()];capture["skew"]=None
        result=compare(plan,json.dumps(capture).encode(),pin)
        self.assertFalse(result["matched"])
        self.assertEqual(result["metrics"],{"zscore":"different","skew":"nonfinite","kurtosis":"matched"})
        with self.assertRaises(ValueError):compare(plan,json.dumps(capture).encode(),"0"*64)
        capture["skew"]="nan"
        with self.assertRaises(ValueError):compare(plan,json.dumps(capture).encode(),pin)
