import unittest
from finite_range_slice_receipt import expected,sequence,review

class TestRange(unittest.TestCase):
    def test_huge(self):
        p={'range':[0,10**17,1],'slice':[None,None,3]};r=expected(p)
        self.assertEqual(r['count'],33333333333333334)
        self.assertEqual(r['last'],99999999999999999)
        self.assertFalse(review(p,{'range':[0,99999999999999996,3],'declared_count':33333333333333332})['matched'])
    def test_small_exhaustive(self):
        for a in range(-3,4):
            for b in range(-3,4):
                for d in (-3,-1,1,3):
                    for k in (-3,-1,1,3):
                        for i,j in ((None,None),(1,-1),(-5,5),(2,0)):
                            p={'range':[a,b,d],'slice':[i,j,k]};want=list(range(a,b,d)[slice(i,j,k)]);got=expected(p)
                            self.assertEqual(got,dict(count=len(want),first=want[0] if want else None,last=want[-1] if want else None,step=want[1]-want[0] if len(want)>1 else None))
    def test_metadata(self):
        p={'range':[0,8,1],'slice':[None,None,2]};self.assertTrue(review(p,{'range':[0,7,2],'declared_count':4})['matched']);self.assertFalse(review(p,{'range':[0,8,2],'declared_count':5})['matched'])
    def test_invalid(self):
        for p in ({'range':[0,1,0],'slice':[None,None,None]},{'range':[0,1,1],'slice':[None,None,0]},{'range':[0,1.0,1],'slice':[None,None,None]}):
            with self.assertRaises(ValueError):expected(p)
    def test_pinned_fixture(self):
        from finite_range_slice_receipt import read,slice_descriptor
        from pathlib import Path
        root=Path(__file__).parent/'examples/finite-range-slice'
        plan=read(root/'plan.json','65230f0fcb0d2906bc4a7a63111865ca4d1946473d58a11eedce7f04cd6a84b4')
        self.assertFalse(review(plan,read(root/'native.json'))['matched']);self.assertTrue(review(plan,read(root/'exact.json'))['matched'])
        self.assertEqual(slice_descriptor(plan),[0,10**17,3])
