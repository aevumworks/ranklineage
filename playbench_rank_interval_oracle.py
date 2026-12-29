"""Independent ordered-draw / opponent-subset oracle for the pinned public PlayBench study."""
import argparse
from bisect import bisect_right
from collections import Counter
import csv
from decimal import Decimal
import hashlib
import io
from itertools import product
import json
from math import prod
from pathlib import Path

DATA_SHA="106fd41a487d2fba2033a343346bfb498967aba4faca6d1deb14caea7207a0f8"

def verify(data,reported):
    if hashlib.sha256(data).hexdigest()!=DATA_SHA:raise ValueError("pinned public data required")
    rows=list(csv.DictReader(io.StringIO(data.decode("utf8"))))
    groups={}
    for row in rows:
        if row["phase"]!="blind":continue
        cents=Decimal(row["score"])*100
        if cents!=int(cents):raise ValueError("expected exact cents")
        starts=groups.setdefault(row["model"],{}).setdefault(row["stage"],{})
        start=int(row["warmup_ticks"])
        if start in starts:raise ValueError("duplicate start")
        starts[start]=int(cents)
    models=sorted(groups);stages=sorted(groups[models[0]])
    if len(rows)!=360 or len(models)!=10 or len(stages)!=3:
        raise ValueError("unexpected source roster")
    if any(sorted(groups[m])!=stages or any(tuple(sorted(groups[m][s]))!=(11,29,47) for s in stages) for m in models):
        raise ValueError("unexpected stage/start grid")
    values={m:[tuple(groups[m][s][i] for i in (11,29,47)) for s in stages] for m in models}
    # The primary method convolves per-model discrete sums, then multiplies
    # small Bernoulli polynomials. The independent oracle explicitly expands
    # all ordered per-model choices and all subsets of higher-ranked opponents.
    choices=list(product(range(3),repeat=9))
    def score(m,choice):
        return sum(values[m][j//3][i] for j,i in enumerate(choice))
    d={m:Counter(score(m,c) for c in choices) for m in models}
    cdf={}
    for m,c in d.items():
        keys=sorted(c);s=[0]
        for k in keys:s.append(s[-1]+c[k])
        cdf[m]=keys,s
    N=len(choices);subsets=list(product((0,1),repeat=len(models)-1))
    if reported.get("independent_denominator")!=str(N**len(models)) or reported.get("paired_denominator")!=str(N):
        raise ValueError("rank mass denominator mismatch")
    compared=0
    for m in models:
        result=[0]*len(models);others=[o for o in models if o!=m]
        for focal,weight in d[m].items():
            ps=[]
            for other in others:
                keys,cum=cdf[other];ng=cum[bisect_right(keys,focal)]
                ps.append((ng,N-ng))
            for assignment in subsets:
                result[sum(assignment)]+=weight*prod(ps[j][i] for j,i in enumerate(assignment))
        if [str(v) for v in result]!=reported["independent"][m]["rank_counts"]:
            raise ValueError("independent rank mass disagreement")
        compared+=len(result)
    paired={m:Counter() for m in models}
    for choice in choices:
        totals={m:score(m,choice) for m in models}
        for m,v in totals.items():paired[m][1+sum(x>v for x in totals.values())]+=1
    for m in models:
        if [str(paired[m][rank]) for rank in range(1,len(models)+1)]!=reported["paired"][m]["rank_counts"]:
            raise ValueError("paired rank mass disagreement")
        compared+=len(models)
    return {"matched":True,"models":len(models),"ordered_draws_per_model":N,
            "opponent_subsets_per_focal_score":len(subsets),"rank_mass_counts_compared":compared,
            "distinct_score_support":{m:len(d[m]) for m in models}}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("data",type=Path);p.add_argument("reported",type=Path)
    a=p.parse_args()
    try:
        with a.data.open("rb") as f:data=f.read(2*1024*1024+1)
        with a.reported.open("rb") as f:raw=f.read(2*1024*1024+1)
        if len(data)>2*1024*1024 or len(raw)>2*1024*1024:raise ValueError("input budget")
        result=verify(data,json.loads(raw))
    except (OSError,ValueError,KeyError,TypeError,RecursionError):p.exit(2,"pinned rank oracle unavailable or disagrees\n")
    print(json.dumps(result,sort_keys=True))
if __name__=="__main__":main()
