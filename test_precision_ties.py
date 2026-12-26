from itertools import product,combinations
from fractions import Fraction
import unittest
from precision_ties import assess


class PrecisionTieTests(unittest.TestCase):
    def test_exhaustively_enumerated_maximal_score_subsets(self):
        checks=0
        for n in range(1,5):
            for cells in product(list(product((-1,0,1),(False,True))), repeat=n):
                rows=[{"id":str(i),"score":v,"relevant":r} for i,(v,r) in enumerate(cells)]
                for k in range(1,n+1):
                    alternatives=[(sum(cells[i][0] for i in s),sum(cells[i][1] for i in s))
                                  for s in combinations(range(n),k)]
                    highest=max(x[0] for x in alternatives)
                    counts=[x[1] for x in alternatives if x[0]==highest]
                    expected=[min(counts),max(counts)]
                    result=assess(rows,k)
                    self.assertEqual(result["relevant_count_bounds"],expected)
                    self.assertEqual(result["precision_bounds"],[str(Fraction(x,k)) for x in expected])
                    checks+=1
        self.assertEqual(checks,5910)

    def test_invalid_rosters_refused(self):
        valid=[{"id":"a","score":0,"relevant":True}]
        for rows,k in (([],1),(valid,0),(valid,True),(valid,2),
                       (valid*2,1),([{"id":"a","score":True,"relevant":True}],1),
                       ([{"id":"a","score":0,"relevant":1}],1)):
            with self.assertRaises(ValueError): assess(rows,k)
