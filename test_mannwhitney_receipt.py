import itertools,unittest
from mannwhitney_receipt import reference

class MannWhitneyTests(unittest.TestCase):
    def test_pair_oracle_and_swap(self):
        samples=[x for n in (1,2,3) for x in itertools.product((-1,0,1),repeat=n)]
        for a in samples:
            for b in samples:
                got=reference(a,b)
                want=sum(2*(x>y)+(x==y) for x in a for y in b)
                self.assertEqual(got["twice_u"],want)
                swapped=reference(b,a)
                self.assertEqual(want+swapped["twice_u"],2*len(a)*len(b))
                self.assertEqual(got["pvalue"],swapped["pvalue"])
                self.assertEqual(got,reference(a[::-1],b[::-1]))
    def test_degenerate_and_separated(self):
        self.assertEqual(reference([0]*11587,[0]*11587)["twice_u"],11587**2)
        self.assertIsNone(reference([0]*11587,[0]*11587)["pvalue"])
        self.assertEqual(reference([1],[0])["pvalue"],1)
        self.assertLess(reference([1]*10,[0]*10)["pvalue"],.001)
    def test_refuses_invalid(self):
        for a in ([],[True],[1.5],[2**24+1]):
            with self.assertRaises(ValueError):reference(a,[0])
