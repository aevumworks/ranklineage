import itertools,math,unittest
from softmax_migration_receipt import expected,review

class SoftmaxMigrationTests(unittest.TestCase):
    def test_same_shape_different_normalization(self):
        p={"shape":[2,2,2],"values":[0]*8,"axis":None,"opset":11}
        a=expected(**p);b=expected(**{**p,"opset":13})
        self.assertEqual(a["values"],[.25]*8);self.assertEqual(b["values"],[.5]*8)
        self.assertFalse(review(p,{"shape":p["shape"],"values":b["values"]})["matched"])
        self.assertTrue(review(p,{"shape":p["shape"],"values":a["values"]})["matched"])

    def test_explicit_last_axis_is_same(self):
        for shape in ([2,3],[2,2,3]):
            values=list(range(math.prod(shape)))
            a=expected(shape,values,-1,11);b=expected(shape,values,-1,13)
            self.assertEqual(a["values"],b["values"])

    def test_probability_sum_independent_groups(self):
        for values in itertools.product((-2,0,2),repeat=4):
            for op in (11,13):
                for axis in (0,1,-1,None):
                    r=expected([2,2],list(values),axis,op)
                    self.assertAlmostEqual(sum(r["values"]),r["normalization_groups"])

    def test_invalid(self):
        for axis in ([0],True,2,-3):
            with self.assertRaises(ValueError):expected([2,2],[0]*4,axis,11)
        with self.assertRaises(ValueError):expected([2,2],[0,float("nan"),0,0],1,13)
        p={"shape":[2,2],"values":[0]*4,"axis":1,"opset":13}
        self.assertFalse(review(p,{"shape":[4],"values":[.5]*4})["matched"])
        with self.assertRaises(ValueError):review(p,{"shape":[2,2],"values":[0,0,0,float("nan")]})
