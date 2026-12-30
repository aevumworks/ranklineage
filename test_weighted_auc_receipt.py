import itertools
import unittest
from fractions import Fraction
from weighted_auc_receipt import compare, weighted_auc

class WeightedAucTests(unittest.TestCase):
    def test_all_small_pair_orders_and_weights(self):
        labels=[1,1,0,0]
        count=0
        for scores in itertools.product(range(3),repeat=4):
            for weights in itertools.product(range(3),repeat=4):
                p=sum(weights[:2]);n=sum(weights[2:])
                if not p or not n:continue
                pairs=[(scores[i],scores[j],weights[i]*weights[j]) for i in (0,1) for j in (2,3)]
                wins=sum(w for a,b,w in pairs if a>b)
                ties=sum(w for a,b,w in pairs if a==b)
                r=weighted_auc(labels,scores,weights)
                self.assertEqual((r["wins"],r["ties"],Fraction(r["auc"])),(wins,ties,Fraction(2*wins+ties,2*p*n)))
                count+=1
        self.assertEqual(count,5184)

    def test_wrong_unweighted_value(self):
        labels=[1,0,0];scores=[1,0,2]
        self.assertEqual(weighted_auc(labels,scores,[1,1,1])["auc"],"1/2")
        self.assertEqual(weighted_auc(labels,scores,[1,1,3])["auc"],"1/4")
        self.assertFalse(compare(labels,scores,[1,1,3],"1/2")["matched"])
        self.assertTrue(compare(labels,scores,[1,1,3],"1/4")["matched"])

    def test_zero_mass_is_undefined(self):
        for weights in ([0,1],[1,0],[0,0]):
            with self.assertRaises(ValueError):weighted_auc([1,0],[1,0],weights)
        self.assertEqual(weighted_auc([1,0,0],[0,0,1],[2,2,0])["auc"],"1/2")

    def test_invalid_roster(self):
        for labels,scores,weights in [([True,0],[1,0],[1,1]),([1,0],[float("nan"),0],[1,1]),
                ([1,0],[1,0],[1,-1]),([1,0],[1,0],[1,0.5]),([1,0],[1],[1,1]),([1,0],[1,0],[1,10**9+1])]:
            with self.subTest(labels=labels,scores=scores,weights=weights):
                with self.assertRaises(ValueError):weighted_auc(labels,scores,weights)

    def test_row_order_and_weight_scale(self):
        x=weighted_auc([1,0,1],[3,2,2],[1,2,3])
        y=weighted_auc([1,1,0],[2,3,2],[9,3,6])
        self.assertEqual(x["auc"],y["auc"])
