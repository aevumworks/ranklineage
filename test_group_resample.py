from fractions import Fraction
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from group_resample import assess


class GroupResampleTests(unittest.TestCase):
    def test_exhaustive_unequal_group_sizes_and_signed_deltas(self):
        for n in range(1,5):
            for deltas in itertools.product(range(-2,3),repeat=n):
                groups=[{"id":str(i),"rows":3+i,"a_only":max(d,0),"b_only":max(-d,0)}
                        for i,d in enumerate(deltas)]
                expected={"a_ahead":0,"tie":0,"b_ahead":0}
                for draws in itertools.product(range(n),repeat=n):
                    denom=sum(groups[i]["rows"] for i in draws)
                    difference=Fraction(sum(deltas[i] for i in draws),denom)
                    expected["a_ahead" if difference>0 else "b_ahead" if difference<0 else "tie"]+=1
                observed=assess(groups)
                self.assertEqual(observed["outcome_counts"],{k:str(v) for k,v in expected.items()})
                self.assertEqual(observed["ordered_group_draws"],str(n**n))

    def test_unavailable_invalid_and_duplicate_json(self):
        for groups in ([],[{"id":"x","rows":1,"a_only":1,"b_only":1}],
                       [{"id":"x","rows":True,"a_only":0,"b_only":0}],
                       [{"id":"x","rows":1,"a_only":0,"b_only":0}]*2):
            with self.assertRaises(ValueError):
                assess(groups)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"counts.json"
            p.write_text('[{"id":"a","rows":1,"rows":2,"a_only":0,"b_only":0}]')
            result=subprocess.run([sys.executable,"group_resample.py",str(p)],capture_output=True,text=True)
            self.assertEqual(result.returncode,2)

    def test_frozen_actual_fingerprints_and_exact_distribution(self):
        root=Path(__file__).resolve().parent
        new=json.loads((root/"digits-group-resample-observed.json").read_bytes())
        old=json.loads((root/"digits-paired-observed.json").read_bytes())
        self.assertEqual(new["prediction_sha256"],old["prediction_sha256"])
        self.assertEqual(new["test_index_sha256"],old["test_index_sha256"])
        self.assertEqual(new["joint_counts"],[527,6,3,4])
        self.assertEqual(sum(g["a_only"] for g in new["groups"]),6)
        self.assertEqual(sum(g["b_only"] for g in new["groups"]),3)
        self.assertEqual(assess(new["groups"]),new["whole_label_group_draws"])
        self.assertEqual(new["whole_label_group_draws"]["outcome_counts"],
                         {"a_ahead":"7522777383","tie":"911538913","b_ahead":"1565683704"})
