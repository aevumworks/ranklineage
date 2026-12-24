from fractions import Fraction as F
from itertools import product, combinations
import unittest
from lexglue_rounding import aggregate, bounds, relations, report


class RoundingTests(unittest.TestCase):
    def test_monotone_bounds_equal_endpoints_of_exhaustive_grid(self):
        for x in ([F(0),F(1,2),F(100)], [F(40),F(60),F(80)]):
            endpoints = [(max(F(0),v-F(1,20)),min(F(100),v+F(1,20))) for v in x]
            for method in ("arithmetic","harmonic","geometric"):
                exact=[aggregate(v,method) for v in product(*endpoints)]
                self.assertEqual(bounds(x,method),(min(exact),max(exact)))

    def test_touching_closed_intervals_do_not_prove_strict_relation(self):
        a={"a":bounds([F(50)],"arithmetic"),
           "b":bounds([F(501,10)],"arithmetic")}
        self.assertEqual(relations(a),{("a","b"):0})
        self.assertEqual(report(a)["possible_winners"],["a","b"])
        self.assertEqual(report(a)["guaranteed_unique_winners"],[])

    def test_winner_and_pair_guarantees_match_independent_endpoint_oracle(self):
        ranges={"a":(F(2),F(3)), "b":(F(1),F(2)), "c":(F(0),F(1))}
        names=sorted(ranges)
        scenarios=[dict(zip(names,values)) for values in product(*(ranges[n] for n in names))]
        result=report(ranges)
        possible=sorted({a for r in scenarios for a in names if r[a]==max(r.values())})
        guaranteed=[a for a in names if all(all(a==b or r[a]>r[b] for b in names) for r in scenarios)]
        self.assertEqual(result["possible_winners"],possible)
        self.assertEqual(result["guaranteed_unique_winners"],guaranteed)
        for a,b in combinations(names,2):
            expected=1 if all(r[a]>r[b] for r in scenarios) else -1 if all(r[a]<r[b] for r in scenarios) else 0
            self.assertEqual(relations(ranges)[a,b],expected)
