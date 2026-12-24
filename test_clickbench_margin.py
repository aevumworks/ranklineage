from fractions import Fraction
from itertools import combinations, product
from math import prod
import unittest

from clickbench_margin import margin, omission_distance


def brute(a, b):
    for k in range(len(a)):
        for omitted in combinations(range(len(a)), k):
            if prod(x for i, x in enumerate(b) if i not in omitted) < prod(
                x for i, x in enumerate(a) if i not in omitted
            ):
                return k
    return None


class OmissionTests(unittest.TestCase):
    def test_exhaustive_small_rational_vectors(self):
        factors = (Fraction(1, 2), Fraction(1), Fraction(2))
        for n in range(1, 5):
            vectors = list(product(factors, repeat=n))
            for a in vectors:
                for b in vectors:
                    self.assertEqual(omission_distance(a, b), brute(a, b))

    def test_strict_not_tie(self):
        self.assertIsNone(omission_distance((1, 1), (2, 1)))
        self.assertEqual(omission_distance((1, 1), (3, Fraction(1, 2))), 1)

    def test_no_empty_subset_or_invalid_factors(self):
        self.assertIsNone(omission_distance((1,), (2,)))
        for a, b in (((), ()), ((1,), (1, 2)), ((1,), (0,)), ((1.,), (2,))):
            with self.assertRaises(ValueError):
                omission_distance(a, b)

    def test_tied_leaders_reported_separately(self):
        self.assertFalse(margin({"A": (1, 2), "B": (2, 1)})["unique_leader"])

    def test_counts_partition_challengers(self):
        r = margin({"A": (1, 1), "B": (3, Fraction(1, 2)), "C": (2, 2)})
        self.assertEqual(r["minimum_omissions_for_strict_overtake"], 1)
        self.assertEqual(r["challenger_counts_by_minimum"], {1: 1})
        self.assertEqual(r["no_strict_overtake_on_any_nonempty_subset"], 1)
