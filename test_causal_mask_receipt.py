import unittest
from causal_mask_receipt import expand,causal_allowed,uniform_values,review
class CausalMaskTests(unittest.TestCase):
    def test_broadcast_and_empty_query(self):
        p={"queries":2,"keys":4,"shape":[4],"values":[False,True,True,True]}
        expected={"shape":[2,4],"values":p["values"]*2}
        for shape in ([4],[1,4],[1,1,4],[1,1,1,4]):
            plan=dict(p,shape=shape)
            self.assertEqual(expand(plan),expected)
            self.assertEqual(causal_allowed(plan),[[],[1]])
            self.assertEqual(uniform_values(plan,[0,1,2,3]),[[0,1],[1,1]])
            self.assertTrue(review(plan,expected)["matched"])
    def test_full_rows_do_not_collapse(self):
        p={"queries":2,"keys":2,"shape":[2,2],"values":[True,False,False,True]}
        self.assertEqual(causal_allowed(p),[[0],[1]])
        self.assertFalse(review(p,{"shape":[2,2],"values":[True,False]*2})["matched"])
        with self.assertRaises(ValueError):expand(dict(p,shape=[2,1,2,2]))
        with self.assertRaises(ValueError):expand(dict(p,values=[1,False,False,True]))
