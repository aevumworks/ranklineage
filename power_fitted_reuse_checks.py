import unittest
import numpy as np
from sklearn.preprocessing import PowerTransformer
from power_fitted_reuse import FittedColumnReuse

class FittedReuseTest(unittest.TestCase):
    def test_divergent_inference_and_cross_group(self):
        # Columns 0 and 1 share fit state; inference values differ.
        # Columns 0 and 2 now have equal inputs but different fit state.
        x=np.array([[1.,1.,10.],[2.,2.,20.],[5.,5.,50.],[9.,9.,90.]])
        t=np.array([[2.,7.,2.],[4.,8.,4.]])
        full=PowerTransformer().fit(np.asfortranarray(x))
        reused=FittedColumnReuse().fit(x)
        actual=reused.transform(t);expected=full.transform(np.asfortranarray(t))
        self.assertEqual(actual.tobytes(),expected.tobytes())
        self.assertEqual(reused.last_transform_rounds_,2)
        self.assertFalse(np.array_equal(actual[:,0],actual[:,1]))
        self.assertFalse(np.array_equal(actual[:,0],actual[:,2]))

    def test_shape_and_missing(self):
        x=np.array([[1.,1.],[2.,2.],[4.,4.]])
        m=FittedColumnReuse()
        with self.assertRaises(ValueError):m.transform(x)
        m.fit(x)
        with self.assertRaises(ValueError):m.transform(x[:,0:1])
        v=np.full((2,2),np.nan)
        self.assertTrue(np.isnan(m.transform(v)).all())
        self.assertEqual(m.last_transform_rounds_,1)

    def test_refuse_excessive_schedule(self):
        x=np.column_stack([np.arange(1.,7.)+i for i in range(10)]+[np.arange(1.,7.)]*50)
        t=np.arange(x.shape[1],dtype='float64').reshape(1,-1)
        m=FittedColumnReuse().fit(x)
        with self.assertRaises(ValueError):m.transform(t)
