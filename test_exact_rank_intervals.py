import io,itertools,unittest
from collections import Counter
from fractions import Fraction
from exact_rank_intervals import assess,quantiles
from rankdiff import load_rows

def fixture(groups):
    lines=["model,stage,phase,episode,warmup_ticks,score"]
    for m,stages in groups.items():
        for s,values in stages.items():
            for i,v in enumerate(values):lines.append(f"{m},{s},blind,r{i},{i},{v}")
    return load_rows(io.StringIO("\n".join(lines)))

def brute(groups):
    models=sorted(groups);stages=sorted(groups[models[0]])
    lengths=[len(groups[models[0]][s]) for s in stages]
    selections=list(itertools.product(*(range(n) for n in lengths for _ in range(n))))
    def score(m,idx):
        i=0;total=Fraction(0)
        for s,n in zip(stages,lengths):
            total+=sum(Fraction(groups[m][s][j]) for j in idx[i:i+n])/n
            i+=n
        return total
    distributions={m:[score(m,i) for i in selections] for m in models}
    def counts(cases):
        c={m:Counter() for m in models}
        for vals in cases:
            for m,v in zip(models,vals):c[m][1+sum(w>v for w in vals)]+=1
        return {m:[str(c[m][i]) for i in range(1,len(models)+1)] for m in models}
    return counts(itertools.product(*(distributions[m] for m in models))),counts(zip(*(distributions[m] for m in models)))

class ExactRankTests(unittest.TestCase):
    def test_exhaustive_two_unequal_stages(self):
        g={"a":{"x":[0,1],"y":[1,2,3]},"b":{"x":[1,0],"y":[2,3,4]}}
        r=assess(fixture(g));ind,pair=brute(g)
        self.assertEqual({m:x["rank_counts"] for m,x in r["independent"].items()},ind)
        self.assertEqual({m:x["rank_counts"] for m,x in r["paired"].items()},pair)
    def test_ties_and_row_order(self):
        g={"a":{"x":[1,2]},"b":{"x":[2,1]},"c":{"x":[1,1]}}
        rows=fixture(g);r=assess(rows)
        self.assertEqual(r,assess(dict(reversed(list(rows.items())))))
        ind,pair=brute(g)
        self.assertEqual({m:x["rank_counts"] for m,x in r["independent"].items()},ind)
        self.assertEqual({m:x["rank_counts"] for m,x in r["paired"].items()},pair)
        self.assertEqual(quantiles([5,90,5],100),[1,2])
    def test_refusals(self):
        with self.assertRaises(ValueError):assess(fixture({"a":{"x":[1,2]},"b":{"x":[2]}}))
        with self.assertRaises(ValueError):assess(fixture({"a":{"x":list(range(9))},"b":{"x":list(range(9))}}))
