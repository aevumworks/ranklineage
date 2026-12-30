import itertools
import json
from pathlib import Path
from fractions import Fraction
import importlib.util
import unittest
from probability_brier_receipt import assess,order_groups,ece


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

    def test_ece_boundary_and_cancellation(self):
        rows=[{'id':'x','truth':True,'a':'1/4','b':'0'},
              {'id':'y','truth':False,'a':'3/4','b':'0'}]
        report=assess(rows,ece_bins=[1,2,4])
        self.assertEqual([r['a_ece'] for r in report['ece_equal_width']],['0','3/4','3/4'])
        self.assertTrue(report['ece_strict_winner_changes'])
        self.assertEqual(ece([Fraction(0),Fraction(1,2),Fraction(1)],[0,1,0],2),(Fraction(1,6),2))
        for bins in ([],[0],[129],[1,1],[True],list(range(1,18))):
            with self.assertRaises(ValueError):assess(rows,ece_bins=bins)

    def test_integer_grid_matches_fraction_reference_across_bins(self):
        from random import Random
        rng=Random(241)
        for _ in range(64):
            def value():
                den=rng.choice((1,3,5,7,11,97,1001))
                return Fraction(rng.randrange(den+1),den)
            a=[value() for _ in range(23)]
            b=[value() for _ in a]
            truth=[rng.randrange(2) for _ in a]
            rows=[dict(id=str(i),truth=bool(y),a=str(x),b=str(z))
                  for i,(x,z,y) in enumerate(zip(a,b,truth))]
            bins=[1,2,3,7,11,32,127,128]
            result=assess(rows,ece_bins=bins)
            expected=[sum((q-y)**2 for q,y in zip(v,truth))/len(truth) for v in (a,b)]
            self.assertEqual([result['a_brier'],result['b_brier']],list(map(str,expected)))
            self.assertEqual(result['b_minus_a'],str(expected[1]-expected[0]))
            self.assertEqual(result['same_weak_order'],order_groups(a)==order_groups(b))
            self.assertEqual(result['same_threshold_half_decisions'],
                             all((p>=Fraction(1,2))==(q>=Fraction(1,2)) for p,q in zip(a,b)))
            for got,n in zip(result['ece_equal_width'],bins):
                ae,ac=ece(a,truth,n);be,bc=ece(b,truth,n)
                self.assertEqual((got['a_ece'],got['b_ece'],got['b_minus_a']),(str(ae),str(be),str(be-ae)))
                self.assertEqual((got['a_occupied_bins'],got['b_occupied_bins']),(ac,bc))
                self.assertEqual(got['lower_ece'],'a' if ae<be else 'b' if be<ae else 'tie')

    def test_nested_bin_refinement_never_decreases_sample_ece(self):
        points=[Fraction(i,4) for i in range(5)]
        for prediction,truth in itertools.product(itertools.product(points,repeat=3),
                                                itertools.product((0,1),repeat=3)):
            values=[ece(prediction,truth,n)[0] for n in (1,2,4,8)]
            self.assertEqual(values,sorted(values))

    @unittest.skipUnless(importlib.util.find_spec('sklearn'),'optional sklearn replay')
    def test_actual_digits_bin_count_changes_order(self):
        from digits_calibration_bins import replay
        r=replay()
        self.assertEqual((r['rows'],r['knn'],r['bins']),(540,[3,11],[1,2,4,8,16,32]))
        frozen=json.loads(Path(__file__).with_name('digits-calibration-bins-observed.json').read_text())
        if (r['sklearn'],r['numpy'],r['vote_sha256'])==(frozen['sklearn'],frozen['numpy'],frozen['vote_sha256']):
            self.assertEqual(r,frozen)
            self.assertEqual([g['digit'] for g in r['groups'] if g['ece_strict_winner_changes']],[0,4,5,8])

    def test_grouped_repeated_probabilities_against_independent_direct_fraction_sums(self):
        from random import Random
        rng=Random(73)
        for n,mode in ((1000,"repeated"),(1025,"mixed"),(1025,"unique"),(10000,"repeated")):
            a=[Fraction(rng.randrange(5),4) if mode!="unique" else Fraction(i,n) for i in range(n)]
            b=[Fraction(rng.randrange(5),4) if mode=="repeated" else Fraction(n-i,n) for i in range(n)]
            truth=[rng.randrange(2) for _ in a]
            rows=[dict(id=str(i),truth=bool(y),a=str(x),b=str(z))
                  for i,(x,z,y) in enumerate(zip(a,b,truth))]
            bins=[1,2,3,7,16,128]
            result=assess(rows,ece_bins=bins)
            expected=[sum((q-y)**2 for q,y in zip(v,truth))/n for v in (a,b)]
            self.assertEqual([result["a_brier"],result["b_brier"]],list(map(str,expected)))
            self.assertEqual(result["same_weak_order"],order_groups(a)==order_groups(b))
            for got,k in zip(result["ece_equal_width"],bins):
                ae,ac=ece(a,truth,k);be,bc=ece(b,truth,k)
                self.assertEqual((got["a_ece"],got["b_ece"],got["b_minus_a"]),(str(ae),str(be),str(be-ae)))
                self.assertEqual((got["a_occupied_bins"],got["b_occupied_bins"]),(ac,bc))
            rows[-1]={**rows[-1],"a":"1.0001"}
            with self.assertRaises(ValueError):assess(rows,ece_bins=bins)
