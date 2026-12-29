import itertools,unittest
from weighted_quantile_receipt import reference,qualify,MAX_WEIGHT
class WeightedQuantileTests(unittest.TestCase):
    def test_all_permutations_and_endpoints(self):
        v=[100,"+inf",2];w=[0,2,3]
        for order in itertools.permutations(range(3)):
            a=[v[j] for j in order];b=[w[j] for j in order]
            self.assertEqual(reference(a,b,7,10),"+inf")
            self.assertEqual(reference(a,b,0,1),2)
            self.assertEqual(reference(a,b,3,5),2)
            self.assertEqual(reference(a,b,1,1),"+inf")
        # Zero weight never determines the min/max. Infinite values survive.
        self.assertEqual(reference(["-inf","+inf",3],[0,0,1],1,1),3)
        self.assertEqual(reference(["-inf","+inf"],[MAX_WEIGHT,MAX_WEIGHT],1,2),"-inf")
        self.assertEqual(reference(["-inf","+inf"],[MAX_WEIGHT,MAX_WEIGHT],1,1),"+inf")
        self.assertFalse(qualify(None,"+inf"));self.assertTrue(qualify("+inf","+inf"))
    def test_unavailable(self):
        for v,w,num,den in [([1],[0],1,2),([1],[True],1,2),([1],[-1],1,2),
                            ([1.0],[1],1,2),([True],[1],1,2),([1],[1],0,0),
                            ([1],[1],2,1),([1],[MAX_WEIGHT+1],1,2),([2**53+1],[1],1,2)]:
            with self.assertRaises(ValueError):reference(v,w,num,den)
