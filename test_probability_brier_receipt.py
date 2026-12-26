import itertools
import json
from pathlib import Path
from fractions import Fraction
import importlib.util
import unittest
from probability_brier_receipt import assess,order_groups


class ProbabilityReceiptTests(unittest.TestCase):
    def test_exact_brier_and_rank_order_are_separate(self):
        rows=[{'id':'one','truth':True,'a':'1','b':'3/4'},
              {'id':'two','truth':False,'a':'0','b':'1/4'}]
        r=assess(rows)
        self.assertEqual((r['a_brier'],r['b_brier'],r['b_minus_a']),('0','1/16','1/16'))
        self.assertTrue(r['same_weak_order'] and r['same_threshold_half_decisions'])
        for change in ('NaN','1.1','0/0',1):
            with self.assertRaises(ValueError):assess([dict(rows[0],a=change)])
        with self.assertRaises(ValueError):assess([rows[0],rows[0]])
        self.assertFalse(assess([dict(rows[0],b='0'),rows[1]])['same_weak_order'])

    def test_exhaustive_rank_and_tie_equivalence(self):
        vectors=list(itertools.product([Fraction(0),Fraction(1,2),Fraction(1)],repeat=3))
        # Independent pairwise sign comparison, including every tie.
        sign=lambda x:(x>0)-(x<0)
        for a,b in itertools.product(vectors,repeat=2):
            same=all(sign(a[i]-a[j])==sign(b[i]-b[j]) for i,j in itertools.combinations(range(3),2))
            self.assertEqual(order_groups(a)==order_groups(b),same)

    @unittest.skipUnless(importlib.util.find_spec('sklearn'),'optional sklearn replay')
    def test_actual_digits_forecasts_rank_identical_brier_worse(self):
        from digits_probability_replay import replay
        r=replay();self.assertEqual((r['rows'],r['k'],len(r['groups'])),(540,11,10))
        self.assertTrue(all(g['same_weak_order'] and g['same_threshold_half_decisions'] and Fraction(g['b_minus_a'])>0 for g in r['groups']))
        recorded=json.loads(Path(__file__).with_name('digits-probability-observed.json').read_text())
        if (r['sklearn'],r['numpy'],r['vote_sha256'])==(recorded['sklearn'],recorded['numpy'],recorded['vote_sha256']):
            self.assertEqual([(g['a_brier'],g['b_brier']) for g in r['groups']],[(g['a_brier'],g['b_brier']) for g in recorded['groups']])
