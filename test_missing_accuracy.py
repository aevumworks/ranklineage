from fractions import Fraction
from itertools import product
import unittest
import json
from pathlib import Path
from missing_accuracy import assess


class MissingAccuracyTests(unittest.TestCase):
    def test_exhaustive_small_completions(self):
        checked=0
        for n in (1,2,3):
            for values in product((True,False,None),repeat=2*n):
                rows=[{"id":str(i),"a":values[2*i],"b":values[2*i+1]} for i in range(n)]
                report=assess(rows)
                unknown=[i for i,x in enumerate(values) if x is None]
                differences=set()
                for fill in product((True,False),repeat=len(unknown)):
                    complete=list(values)
                    for i,x in zip(unknown,fill):complete[i]=x
                    differences.add(sum(complete[::2])-sum(complete[1::2]))
                    checked+=1
                lo,hi=map(Fraction,report["full_roster_difference_a_minus_b"])
                self.assertEqual((lo*n,hi*n),(min(differences),max(differences)))
                self.assertEqual(differences,set(range(min(differences),max(differences)+1)))
                expected={("a_ahead" if x>0 else "b_ahead" if x<0 else "tie") for x in differences}
                self.assertEqual(set(report["possible_full_roster_orders"]),expected)
        self.assertEqual(checked,4368)

    def test_frozen_native_observation(self):
        root=Path(__file__).resolve().parent
        data=json.loads((root/"digits-missing-observed.json").read_text())
        before=json.loads((root/"digits-paired-observed.json").read_text())
        self.assertEqual(data["test_index_sha256"],before["test_index_sha256"])
        self.assertEqual(data["prediction_sha256"],before["prediction_sha256"])
        r=data["masked"]
        self.assertEqual(r["observed"],{"a":462,"b":490})
        self.assertEqual(r["correct"],{"a":456,"b":480})
        self.assertEqual(r["shared_count"],420)
        self.assertEqual(list(map(Fraction,r["full_roster_difference_a_minus_b"])),
                         [Fraction(-74,540),Fraction(54,540)])
        self.assertTrue(Fraction(-74,540)<=Fraction(data["full_difference"])<=Fraction(54,540))

    def test_different_denominators_and_refusals(self):
        r=assess([{"id":"1","a":True,"b":True},{"id":"2","a":False,"b":None},
                  {"id":"3","a":None,"b":False}])
        self.assertEqual(r["available_case_accuracy"],{"a":"1/2","b":"1/2"})
        self.assertEqual(r["shared_case_accuracy"],{"a":"1","b":"1"})
        self.assertEqual(r["full_roster_difference_a_minus_b"],["-1/3","1/3"])
        self.assertIsNone(assess([{"id":"1","a":None,"b":True}])["shared_case_accuracy"]["a"])
        for rows in ([],[{"id":"1","a":1,"b":False}],
                     [{"id":"1","a":True,"b":False},{"id":"1","a":None,"b":False}]):
            with self.assertRaises(ValueError):assess(rows)
