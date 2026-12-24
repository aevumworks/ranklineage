from collections import Counter
from fractions import Fraction
from itertools import product
import unittest
from paired_resample import assess_resamples, multinomial
from rankdiff import aggregate,grid,winners

def rows(spec):
    data={}
    for model,stages in spec.items():
        for s,values in enumerate(stages):
            for i,score in enumerate(values):
                data[(model,str(s),"blind",str(i))]=({"warmup_ticks":str(i)},Fraction(score))
    return data


class ResampleTests(unittest.TestCase):
    def test_weighted_result_matches_ordered_oracle_including_ties(self):
        old=rows({"a":[[1,4],[2,7]],"b":[[2,2],[3,4]]})
        new={**old,**rows({"c":[[0,3],[4,6]]})}
        result=assess_resamples(old,new)
        self.assertEqual(result["ordered_resamples"],16)
        self.assertEqual(result["weighted_multisets"],9)
        models,design,cells=grid(new,"blind")
        brute={f"{m}_{k}":Counter() for m in ("arithmetic","harmonic") for k in ("fixed","all")}
        for picks in product(*(list(product(starts,repeat=len(starts))) for starts in design.values())):
            for method in ("arithmetic","harmonic"):
                values={m:aggregate([sum(cells[m,s][i] for i in p)/len(p) for s,p in zip(design,picks)],method) for m in models}
                for key,roster in (("fixed",["a","b"]),("all",models)):
                    brute[f"{method}_{key}"][tuple(winners({m:values[m] for m in roster}))]+=1
        for key,c in brute.items():
            self.assertEqual(c,Counter({tuple(x["models"]):x["count"] for x in result["winner_sets"][key]}))

    def test_tie_and_weight(self):
        data=rows({"a":[[0,0]],"b":[[0,0]]})
        res=assess_resamples(data,data)
        self.assertEqual(res["winner_sets"]["harmonic_fixed"],[{"models":["a","b"],"count":4}])
        self.assertEqual(multinomial((0,0,1)),3)

    def test_refuses_changed_shared_scores(self):
        a=rows({"a":[[1,2]]})
        b=rows({"a":[[1,3]]})
        with self.assertRaises(ValueError):assess_resamples(a,b)
        huge=rows({"a":[list(range(13))]})
        with self.assertRaises(ValueError):assess_resamples(huge,huge)
