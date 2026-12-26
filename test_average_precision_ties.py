from fractions import Fraction
from itertools import product,permutations
import unittest
from average_precision_ties import assess


def actual(order):
    hits=0
    total=Fraction(0)
    for rank,(_,relevant) in enumerate(order,1):
        if relevant:
            hits+=1
            total+=Fraction(hits,rank)
    return total/hits


class AveragePrecisionTieTests(unittest.TestCase):
    def test_all_orderings_on_finite_rosters(self):
        checked=0
        for n in range(1,6):
            for cells in product(tuple(product((0,1),(False,True))),repeat=n):
                if not any(r for _,r in cells):
                    continue
                possible=[actual(order) for order in set(permutations(cells))
                          if all(a[0]>=b[0] for a,b in zip(order,order[1:]))]
                rows=[{"id":str(i),"score":v,"relevant":r} for i,(v,r) in enumerate(cells)]
                expected=[str(min(possible)),str(max(possible))]
                self.assertEqual(assess(rows)["rank_average_precision_bounds"],expected)
                checked+=1
        self.assertEqual(checked,1302)

    def test_invalid_and_degenerate(self):
        for rows in ([],[{"id":"a","score":0,"relevant":False}],
                     [{"id":"a","score":True,"relevant":True}],
                     [{"id":"a","score":0,"relevant":True}]*2):
            with self.assertRaises(ValueError):
                assess(rows)
        self.assertEqual(assess([{"id":"a","score":1,"relevant":True}])
                         ["rank_average_precision_bounds"],["1","1"])
