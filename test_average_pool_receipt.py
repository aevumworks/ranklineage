import unittest
from average_pool_receipt import windows,review
class AveragePoolTests(unittest.TestCase):
    def test_ceil_and_declared_padding(self):
        p=dict(values=[2,4,8],kernel=2,stride=2,pads=[0,0],ceil_mode=True,count_include_pad=True)
        self.assertTrue(review(p,[[3,1],[8,1]])["matched"])
        self.assertFalse(review(p,[[3,1],[4,1]])["matched"])
        self.assertTrue(review(dict(p,pads=[0,1]),[[3,1],[4,1]])["matched"])
        self.assertTrue(review(dict(p,pads=[0,1],count_include_pad=False),[[3,1],[8,1]])["matched"])
        self.assertTrue(review(dict(p,ceil_mode=False),[[3,1]])["matched"])
    def test_rational_and_invalid(self):
        p=dict(values=[1,2,2],kernel=3,stride=3,pads=[0,0],ceil_mode=False,count_include_pad=False)
        self.assertTrue(review(p,[[5,3]])["matched"])
        self.assertFalse(review(p,[[1667,1000]])["matched"])
        with self.assertRaises(ValueError):windows(dict(p,pads=[3,0]))
