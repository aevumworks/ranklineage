from fractions import Fraction as F
from io import StringIO
import unittest

from rankdiff import aggregate, assess, compare_order, load_rows, winners, grid, ranking, _omission_support
from itertools import product, combinations
from random import Random

HEAD = "model,stage,phase,episode,warmup_ticks,score,annot\n"


def data(models, note=""):
    records = []
    for model, values in models.items():
        for i,value in enumerate(values):
            for start in (11,29):
                records.append(f'{model},s{i},blind,e{start},{start},{value},"{note}"\n')
    return load_rows(StringIO(HEAD+"".join(records)))


class TestRankLineage(unittest.TestCase):
    def test_formula_and_roster_are_distinct(self):
        r=assess(data({"A":[1,9],"B":[4,4]}),
                 data({"A":[1,9],"B":[4,4],"C":[8,8]}),"blind")
        self.assertEqual(r["counterfactuals"]["old_harmonic"]["matched_winners"],["B"])
        self.assertEqual(r["counterfactuals"]["new_arithmetic"],
                         {"matched_winners":["A"],"full_winners":["C"]})
        self.assertEqual(r["contrasts"]["formula_with_old_rows"]["reversals"],[["A","B"]])
        self.assertEqual(r["contrasts"]["rows_under_arithmetic"]["reversals"],[])

    def test_ties_do_not_masquerade_as_rank_reversals(self):
        r=assess(data({"B":[4,4],"A":[2,6]}),data({"A":[2,6],"B":[4,4]}),"blind")
        self.assertEqual(r["counterfactuals"]["new_arithmetic"]["matched_winners"],["A","B"])
        self.assertEqual(r["contrasts"]["formula_with_old_rows"]["reversals"],[])
        self.assertEqual(r["contrasts"]["formula_with_old_rows"]["ties_formed"],[["A","B"]])
        self.assertEqual(winners({}),[])

    def test_metadata_can_change_without_performance_change(self):
        models={"A":[1,9],"B":[4,4]}
        r=assess(data(models,"one, two"),data(models,"different"),"blind")
        self.assertEqual((r["rows"]["changed"],r["rows"]["score_changes"]),(8,0))
        self.assertEqual(r["contrasts"]["rows_under_harmonic"]["reversals"],[])

    def test_zero_stage_and_exact_rational_math(self):
        self.assertEqual(aggregate([F(0),F(1)],"harmonic"),0)
        self.assertEqual(aggregate([F(1),F(9)],"harmonic"),F(9,5))

    def test_missing_sample_rejected_not_silently_dropped(self):
        full=data({"A":[1,9],"B":[4,4]})
        missing={k:v for k,v in full.items() if k!=("B","s1","blind","e29")}
        with self.assertRaisesRegex(ValueError,"balanced"):
            assess(full,missing,"blind")

    def test_cached_omissions_match_direct_fraction_ranking(self):
        rng=Random(1625)
        for case in range(24):
            models=["A","B","C","D"]
            stage_counts=[2,3,4]
            text=[]
            for model in models:
                for stage,count in enumerate(stage_counts):
                    for start in range(count):
                        value=0 if case%3==0 and stage==0 and model=="A" else rng.randint(0,9)
                        text.append(f"{model},s{stage},blind,e{start},{start},{value}.125,fixture\n" if value else
                                    f"{model},s{stage},blind,e{start},{start},0,fixture\n")
            dataset=grid(load_rows(StringIO(HEAD+"".join(text))),"blind")
            pairs=list(combinations(models,2))
            expected={pair:[0,0] for pair in pairs}
            for starts in product(*dataset[1].values()):
                leave=dict(zip(dataset[1],starts))
                ar=ranking(dataset,"arithmetic",models,leave)
                h=ranking(dataset,"harmonic",models,leave)
                for x,y in pairs:
                    d=(ar[x]-ar[y])*(h[x]-h[y])
                    expected[x,y][0]+=d<0
                    expected[x,y][1]+=d==0
            report=_omission_support(dataset,pairs)
            self.assertEqual(report["subsets"],24)
            self.assertEqual(report["old_rows_formula_reversals"],[
                {"pair":list(pair),"reversed_subsets":v[0],"tied_subsets":v[1]}
                for pair,v in expected.items()])
            self.assertEqual(_omission_support(dataset,[]),{"subsets":24,"old_rows_formula_reversals":[]})

    def test_common_scope_and_order(self):
        self.assertEqual(compare_order({"a":7},{"b":9})["eligible_pairs"],0)
        x,y={"a":1,"b":3},{"a":4,"b":3}
        self.assertEqual(compare_order(x,y)["reversals"],[["a","b"]])

    def test_duplicate_identity_and_bad_scores_rejected(self):
        first='A,s,blind,e1,11,3,"one, two"\n'
        with self.assertRaisesRegex(ValueError,"duplicate"):
            load_rows(StringIO(HEAD+first+first))
        for value in ["NaN","Inf","-1","", "a"]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                load_rows(StringIO(HEAD+f"A,s,blind,e,11,{value},Text\n"))
        with self.assertRaisesRegex(ValueError,"duplicated CSV fields"):
            load_rows(StringIO(HEAD.replace("annot","score")+first))
