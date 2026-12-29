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

    def test_exact_approval_capture_and_missing(self):
        import hashlib,json
        from weighted_quantile_receipt import compare
        plan=json.dumps({"values":[100,"+inf",2],"weights":[0,2,3],
            "probabilities":[[0,1],[7,10],[1,1]]}).encode()
        pin=hashlib.sha256(plan).hexdigest()
        self.assertTrue(compare(plan,b'[2,"+inf","+inf"]',pin)["matched"])
        self.assertEqual(compare(plan,b'[2,2,null]',pin)["mismatch_indices"],[1,2])
        self.assertEqual(compare(plan,b'[2,"+inf"]',pin)["mismatch_indices"],[2])
        self.assertFalse(compare(plan,b'[2,"+inf","+inf",2]',pin)["matched"])
        for bad in (b'[2,2.0,null]',b'[2,NaN,null]',b'[2,true,null]'):
            with self.assertRaises(ValueError):compare(plan,bad,pin)
        with self.assertRaises(ValueError):compare(plan,b'[2,"+inf","+inf"]',"0"*64)
