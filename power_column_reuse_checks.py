import unittest
import numpy as np
from sklearn.preprocessing import PowerTransformer
from power_column_reuse import transform

class NativeTest(unittest.TestCase):
    def test_signed_zero_is_not_deduped(self):
        x=np.array([[0.,-0.,0.],[0.,-0.,0.],[0.,-0.,0.]])
        y,l,r=transform(x,False)
        self.assertEqual(r['unique'],2)
        p=PowerTransformer(standardize=False);expected=p.fit_transform(np.asfortranarray(x))
        self.assertEqual(y.tobytes(),expected.tobytes())
        self.assertEqual(l.tobytes(),p.lambdas_.tobytes())
    def test_refuse_invalid(self):
        for x in (np.array([[1,2],[3,4]]),np.array([[1.,np.nan],[2.,np.nan]]),np.array([[1.,0],[np.inf,1]])):
            with self.assertRaises(ValueError):transform(x)
    def test_reused_outputs_are_not_aliased(self):
        a=np.array([[1.,1.],[3.,3.],[7.,7.]])
        b,l,r=transform(a)
        self.assertEqual(r['unique'],1)
        old=b[0,1];b[0,0]=9999.
        self.assertEqual(b[0,1],old)
        self.assertEqual(a[0,0],1.)
