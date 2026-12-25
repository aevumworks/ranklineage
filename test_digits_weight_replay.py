import json
from fractions import Fraction
from pathlib import Path
import unittest

from digits_weight_replay import assess


class DigitsWeightReplayTests(unittest.TestCase):
    def test_frozen_actual_counts_exact(self):
        observed = json.loads(Path(__file__).with_name('digits-weight-observed.json').read_text())
        result = assess(observed['support'], observed['hits'])
        self.assertEqual(result['baseline_winners'], ['knn3'])
        self.assertEqual(result['baseline']['knn3'], '533/540')
        self.assertEqual(result['baseline']['logistic'], '53/54')
        self.assertEqual(result['counterfactuals'], observed['counterfactuals'])
        self.assertEqual([len(c['reversals']) for c in result['counterfactuals']],
                         [1,2,0,1,0,1,0,0,1,2])
        self.assertEqual([c['digit'] for c in result['counterfactuals']
                          if c['winners'] != result['baseline_winners']], [8,9])
        for case in result['counterfactuals']:
            digit = case['digit']
            # Independent expanded-count arithmetic, not the product formula.
            denom = sum(n for d,n in enumerate(observed['support'])
                        for _ in range(10 if digit == d else 1))
            for model,counts in observed['hits'].items():
                numer = sum(n for d,n in enumerate(counts)
                            for _ in range(10 if digit == d else 1))
                self.assertEqual(Fraction(numer,denom), Fraction(case['scores'][model]))
        rankings = [sorted(observed['metrics'], key=lambda m: -observed['metrics'][m][metric])
                    for metric in ('accuracy','macro_f1','weighted_f1')]
        self.assertEqual(rankings[0], rankings[1]); self.assertEqual(rankings[0], rankings[2])
