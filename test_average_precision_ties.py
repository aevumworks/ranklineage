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


    def test_large_exact_tie_order_boundary(self):
        import random
        rng=random.Random(512)
        for n,p,score_count in ((256,256,1),(512,255,7),(512,256,7),
                                (1024,700,19),(4096,2048,31),
                                (4096,4096,11),(4096,12,101)):
            cells=[(rng.randrange(score_count),i<p) for i in range(n)]
            rng.shuffle(cells)
            a=actual(sorted(cells,key=lambda r:(-r[0],r[1])))
            b=actual(sorted(cells,key=lambda r:(-r[0],not r[1])))
            rows=[{"id":str(i),"score":v,"relevant":r} for i,(v,r) in enumerate(cells)]
            with self.subTest(n=n,p=p,score_count=score_count):
                result=assess(rows)
                self.assertEqual(result["rank_average_precision_bounds"],[str(a),str(b)])
                self.assertEqual(result["tie_order_changes_rank_ap"],a!=b)


    def test_perfect_prefix_and_unique_score_common_contribution(self):
        for cells in ([(1 if i<2048 else 0,i<2048) for i in range(4096)],
                      [(i,i%2==0) for i in range(4096)],
                      [(3,True)]*256+[(2,True)]*128+[(2,False)]*128+
                      [(1,True)]*256):
            lo=actual(sorted(cells,key=lambda r:(-r[0],r[1])))
            hi=actual(sorted(cells,key=lambda r:(-r[0],not r[1])))
            rows=[{"id":str(i),"score":v,"relevant":r} for i,(v,r) in enumerate(cells)]
            self.assertEqual(assess(rows)["rank_average_precision_bounds"],[str(lo),str(hi)])
