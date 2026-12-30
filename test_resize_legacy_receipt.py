import unittest
from resize_legacy_receipt import expected,review

class LegacyResize(unittest.TestCase):
    def test_down(self):
        p={'shape':[8],'scales':[.75],'values':list(range(8))}
        self.assertEqual(expected(**p),{'shape':[6],'values':[0,2,3,4,6,7]})
        self.assertEqual(review(p,{'shape':[6],'values':[0,1,3,4,5,7]})['changed_positions'],2)
    def test_up(self):
        self.assertEqual(expected([4],[1.5],[1,2,3,4]),{'shape':[6],'values':[1,1,2,3,3,4]})
    def test_two_axes(self):
        p={'shape':[4,2],'scales':[.75,1.5],'values':list(range(8))}
        self.assertEqual(expected(**p),{'shape':[3,3],'values':[0,0,1,4,4,5,6,6,7]})
        self.assertTrue(review(p,expected(**p))['matched'])
        self.assertFalse(review(p,{'shape':[9],'values':expected(**p)['values']})['matched'])
    def test_invalid(self):
        for p in [{'shape':[1],'scales':[.5],'values':[0]}, {'shape':[8],'scales':[.9],'values':list(range(8))},{'shape':[2],'scales':[1],'values':[1,2.0]}]:
            with self.assertRaises(ValueError):expected(**p)
        with self.assertRaises(ValueError):review({'shape':[2],'scales':[1],'values':[1,2]},{'shape':[2],'values':[1]})
