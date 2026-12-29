import unittest,importlib.util
from optimization_gradient_gate import quadratic_receipt,guarded_gradient

class TestQuadratic(unittest.TestCase):
    def test_terminal_independent(self):
        self.assertTrue(quadratic_receipt([0.,0.],True,0.)["accepted"])
        self.assertFalse(quadratic_receipt([0.,1.],True,1.)["accepted"])
        self.assertFalse(quadratic_receipt([0.,1.],True,0.)["objective_agrees"])
        self.assertFalse(quadratic_receipt([0.,0.],False,0.)["accepted"])
    @unittest.skipUnless(importlib.util.find_spec("numpy"),"optional NumPy")
    def test_every_invocation_and_nonfinite(self):
        import numpy as np
        count=0
        def callback(x):
            nonlocal count
            count+=1
            return x if count==1 else x[:-1]
        f=guarded_gradient(callback)
        np.testing.assert_equal(f(np.ones(3)),np.ones(3))
        with self.assertRaises(ValueError):f(np.ones(3))
        for value in ([1.,float("nan")],[[1.],[2.]],[1+1j,2],[True,False],[1.,2.,3.]):
            with self.assertRaises(ValueError):guarded_gradient(lambda x:value)(np.ones(2))
