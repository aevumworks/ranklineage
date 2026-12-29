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
