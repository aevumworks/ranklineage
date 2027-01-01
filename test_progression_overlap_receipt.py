import unittest
from progression_overlap_receipt import overlap,review

class TestOverlap(unittest.TestCase):
    def test_known_empty(self):
        a=[-2,4,2];b=[1,13,3];z=overlap(a,b);self.assertEqual(z['count'],0);self.assertFalse(review({'left':a,'right':b},{'disjoint':False,'intersection':z})['matched'])
    def test_exhaustive(self):
        candidates=[[a,b,d] for a in range(-3,4) for b in range(-3,4) for d in (-3,-1,1,3)]
        for a in candidates:
            for b in candidates:
                vals=sorted(set(range(*a))&set(range(*b)));r=overlap(a,b)
                self.assertEqual(r,dict(count=len(vals),first=vals[0] if vals else None,last=vals[-1] if vals else None,step=vals[1]-vals[0] if len(vals)>1 else None))
    def test_huge(self):
        n=10**100;z=overlap([0,n,2],[0,n,3]);self.assertEqual(z['count'],(n+5)//6);self.assertEqual(z['step'],6);self.assertEqual(z['last']%6,0)
        self.assertEqual(overlap([0,n,2],[1,n,2])['count'],0)
    def test_reverse_and_empty(self):
        self.assertEqual(overlap([9,0,-2],[3,12,3]),dict(count=2,first=3,last=9,step=6));self.assertEqual(overlap([0,0,1],[0,4,1])['count'],0)
    def test_pinned_fixture(self):
        from finite_range_slice_receipt import read
        from pathlib import Path
        root=Path(__file__).parent/'examples/progression-overlap';p=read(root/'plan.json','0e4709a065de781012f5be95e58203dd41e5e9074a63d3c79e0951eb55d88268')
        self.assertFalse(review(p,read(root/'native.json'))['matched']);self.assertTrue(review(p,read(root/'correct.json'))['matched'])
