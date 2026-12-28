import unittest
from strict_binary_rle import intervals

class StrictRLETest(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(intervals("",2,3),[])
        self.assertEqual(intervals("1 2 4 1 6 1",2,3),[(0,2),(3,4),(5,6)])
        self.assertEqual(intervals("1 1 2 1",2,3),[(0,1),(1,2)])
        self.assertEqual(intervals(" 01 002\t6 1 ",2,3),[(0,2),(5,6)])
    def test_structural_invalid(self):
        for rle in ("1","1 1 4","7 1","6 2","9223372036854775807 4","1 9",
                    "3 1 1 1","1 3 3 2","1 0","-1 1"):
            with self.subTest(rle=rle),self.assertRaises(ValueError):intervals(rle,2,3)
    def test_explicit_decimal_policy(self):
        for rle in ("+1 1","1_0 1","１ 1","1.0 1","nan 1"):
            with self.subTest(rle=rle),self.assertRaises(ValueError):intervals(rle,2,3)
    def test_size_and_type_limits(self):
        for height,width in ((True,2),(0,2),(-2,-3),(8000,8000)):
            with self.assertRaises(ValueError):intervals("",height,width)
        with self.assertRaises(ValueError):intervals(None,2,3)

if __name__=="__main__":unittest.main()
