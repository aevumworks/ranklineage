from fractions import Fraction as F
from itertools import combinations, product
import json
from pathlib import Path
import subprocess
import sys
import unittest

from group_weight_threshold import intervals


def at(report, w):
    return {m for m,b in report['winner_intervals'].items()
            if F(b['min_inclusive']) <= w and
            (b['max_inclusive'] is None or w <= F(b['max_inclusive']))}


class GroupWeightThresholdTests(unittest.TestCase):
    def test_public_digits_cli_and_exact_threshold(self):
        source = Path(__file__).with_name('digits-weight-observed.json')
        r = subprocess.run([sys.executable,str(Path(__file__).with_name('group_weight_threshold.py')),str(source)],capture_output=True,text=True,check=True)
        reports = json.loads(r.stdout)
        for d, report in enumerate(reports):
            self.assertEqual(at(report,F(1)),{'knn3'})
            if d in (8,9):
                self.assertEqual(report['winner_intervals'],{
                    'knn3':{'min_inclusive':'1','max_inclusive':'4'},
                    'logistic':{'min_inclusive':'4','max_inclusive':None}})
                self.assertEqual(at(report,F(4)),{'knn3','logistic'})
                self.assertEqual(at(report,F(40000000)),{'logistic'})
            else:
                self.assertEqual(report['winner_intervals'],{
                    'knn3':{'min_inclusive':'1','max_inclusive':None}})

    def test_tie_only_identical_and_dominated(self):
        spec={'first':[5,0],'middle':[3,1],'last':[1,2],
              'same_as_last':[1,2],'dominated':[0,0]}
        r=intervals([5,5],spec,1)
        self.assertEqual(r['winner_intervals']['middle'],{'min_inclusive':'2','max_inclusive':'2'})
        self.assertEqual(at(r,F(2)),{'first','middle','last','same_as_last'})
        self.assertEqual(at(r,F(5,2)),{'last','same_as_last'})
        self.assertNotIn('dominated',r['winner_intervals'])

    def test_independent_all_pair_crossing_partition(self):
        # Complete finite 3-model, 2-group configurations with support 2.
        # Independently evaluate every pair crossing, every open interval
        # midpoint and a point above the last crossing.
        configurations=0
        for rows in product(list(product(range(3),repeat=2)),repeat=3):
            hits={str(i):list(h) for i,h in enumerate(rows)}
            for g in (0,1):
                report=intervals([2,2],hits,g)
                def score(h,w):
                    return sum(x*(w if i==g else 1) for i,x in enumerate(h)) / (2*w+2)
                knots={F(1)}
                for a,b in combinations(rows,2):
                    # Full score crossing evaluated independently by algebra.
                    if a[g]!=b[g]:
                        w=F(b[1-g]-a[1-g], a[g]-b[g])
                        if w>=1: knots.add(w)
                points=sorted(knots)
                probes=points+[(a+b)/2 for a,b in zip(points,points[1:])]+[points[-1]+1]
                for w in probes:
                    values={m:score(h,w) for m,h in hits.items()}
                    want={m for m,v in values.items() if v==max(values.values())}
                    self.assertEqual(at(report,w),want,(rows,g,w))
                configurations+=1
        self.assertEqual(configurations,1458)

    def test_refuse_malformed_counts(self):
        for support,hits,g in (([],{'a':[]},0),([1],{'a':[True]},0),
                               ([1],{'a':[2]},0),([1],{'a':[0]},2),([0],{'a':[0]},0)):
            with self.assertRaises(ValueError): intervals(support,hits,g)
