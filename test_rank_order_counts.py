from fractions import Fraction
from itertools import product
from pathlib import Path
import json
import random
import subprocess
import sys
import unittest

from rankdiff import compare_order, compare_order_counts


def counts(r):
    return {"eligible_pairs":r["eligible_pairs"],"reversal_count":len(r["reversals"]),
            "ties_formed_count":len(r["ties_formed"]),"ties_broken_count":len(r["ties_broken"])}


class RankOrderCountsTests(unittest.TestCase):
    def test_exhaustive_ties(self):
        for n in range(5):
            for a in product(range(3),repeat=n):
                x=dict(enumerate(map(Fraction,a)))
                for b in product(range(3),repeat=n):
                    y=dict(enumerate(map(Fraction,b)))
                    self.assertEqual(compare_order_counts(x,y),counts(compare_order(x,y)))

    def test_mixed_roster_and_fractional_scores(self):
        rng=random.Random(173)
        for _ in range(200):
            a={i:Fraction(rng.randrange(-10,11),rng.randrange(1,8)) for i in range(24) if rng.randrange(5)}
            b={i:Fraction(rng.randrange(-10,11),rng.randrange(1,8)) for i in range(24) if rng.randrange(5)}
            self.assertEqual(compare_order_counts(a,b),counts(compare_order(a,b)))

    def test_large_reverse(self):
        n=20000
        a={i:i for i in range(n)}
        b={i:-i for i in a}
        self.assertEqual(compare_order_counts(a,b),{"eligible_pairs":n*(n-1)//2,
            "reversal_count":n*(n-1)//2,"ties_formed_count":0,"ties_broken_count":0})

    def test_cli_compatibility(self):
        base=[sys.executable,"-S","-B","rankdiff.py","examples/old.csv","examples/new.csv","--no-omissions"]
        a=json.loads(subprocess.check_output(base))
        b=json.loads(subprocess.check_output(base+["--counts-only"]))
        self.assertEqual(b.pop("contrast_mode"),"counts-only")
        want={k:counts(v) for k,v in a.pop("contrasts").items()}
        self.assertEqual(b.pop("contrasts"),want)
        self.assertEqual(a,b)
