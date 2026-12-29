"""Exact conditional empirical rank distributions for balanced arithmetic benchmarks."""
import argparse
from bisect import bisect_right
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement,product
import io
import json
from math import lcm,prod,comb
from pathlib import Path
from paired_resample import multinomial
from rankdiff import load_rows,grid

MAX_INPUT=2*1024*1024
MAX_DRAWS=100_000
MAX_WORK=5_000_000

def convolve(a,b):
    c=Counter()
    for x,m in a.items():
        for y,n in b.items():c[x+y]+=m*n
    return c

def quantiles(counts,denominator):
    if sum(counts)!=denominator:raise ValueError("rank mass does not reconcile")
    out=[]
    for percent in (5,95):
        target=(denominator*percent+99)//100
        seen=0
        for rank,num in enumerate(counts,1):
            seen+=num
            if seen>=target:out.append(rank);break
    return out

def assess(rows,phase="blind"):
    models,design,cells=grid(rows,phase)
    lengths=[len(starts) for starts in design.values()]
    if not 2<=len(models)<=16 or not 1<=len(lengths)<=8 or any(not 1<=n<=8 for n in lengths):
        raise ValueError("exact rank design budget")
    N=prod(n**n for n in lengths)
    multisets=prod(comb(2*n-1,n) for n in lengths)
    if N>MAX_DRAWS or multisets*len(models)**2>MAX_WORK:
        raise ValueError("exact rank work budget")
    # Each stage mean contributes equally, including unequal start counts.
    # Use a common positive scale for integer ordering, not rounding.
    weighted={m:[[cells[m,s][i]/len(starts) for i in starts] for s,starts in design.items()] for m in models}
    scale=1
    for groups in weighted.values():
        for vals in groups:
            for x in vals:
                scale=lcm(scale,x.denominator)
                if scale.bit_length()>256 or x.numerator.bit_length()>256:raise ValueError("score precision budget")
    values={m:[[int(x*scale) for x in stage] for stage in groups] for m,groups in weighted.items()}
    distributions={}
    for m in models:
        counts=Counter({0:1})
        for group in values[m]:
            one=Counter(group)
            for _ in group:counts=convolve(counts,one)
        if sum(counts.values())!=N:raise ValueError("empirical mass mismatch")
        distributions[m]=counts
    if sum(map(len,distributions.values()))*len(models)**2>MAX_WORK:
        raise ValueError("rank convolution work budget exceeded")
    cdfs={}
    for m,counts in distributions.items():
        keys=sorted(counts);cum=[0]
        for k in keys:cum.append(cum[-1]+counts[k])
        cdfs[m]=keys,cum
    den=N**len(models)
    independent={}
    for m in models:
        ranks=[0]*len(models)
        for s,own_weight in distributions[m].items():
            poly=[1]
            for other in models:
                if other==m:continue
                keys,cum=cdfs[other]
                not_greater=cum[bisect_right(keys,s)]
                greater=N-not_greater
                nxt=[0]*(len(poly)+1)
                for i,v in enumerate(poly):
                    nxt[i]+=v*not_greater
                    nxt[i+1]+=v*greater
                poly=nxt
            for i,w in enumerate(poly):ranks[i]+=own_weight*w
        independent[m]=ranks
    # Shared starts retain aligned labels; compress distinct multisets with
    # exact ordered-draw multiplicity.
    stage_choices=[]
    for n in lengths:
        stage_choices.append([(idx,multinomial(idx)) for idx in combinations_with_replacement(range(n),n)])
    paired={m:[0]*len(models) for m in models}
    for choices in product(*stage_choices):
        weight=prod(w for _,w in choices)
        scores={m:sum(sum(values[m][j][i] for i in indexes) for j,(indexes,_) in enumerate(choices)) for m in models}
        for m,v in scores.items():paired[m][sum(other>v for other in scores.values())]+=weight
    def result(counts,denominator):
        return {m:{"interval_90":quantiles(counts[m],denominator),"rank_counts":[str(n) for n in counts[m]]} for m in models}
    return {"phase":phase,"rank_rule":"1_plus_number_strictly_greater","starts_per_stage":dict(zip(design,lengths)),
            "ordered_draws_per_model":N,"paired_denominator":str(N),"independent_denominator":str(den),
            "independent":result(independent,den),"paired":result(paired,N),
            "scope":"conditional empirical arithmetic resampling, not population confidence or model superiority"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("csv",type=Path);p.add_argument("--phase",default="blind");a=p.parse_args()
    try:
        with a.csv.open("rb") as f:raw=f.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError("input budget")
        result=assess(load_rows(io.StringIO(raw.decode("utf-8"))),a.phase)
    except (ValueError,OSError,OverflowError,UnicodeError):
        p.exit(2,"exact resampling evidence unavailable\n")
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":main()
