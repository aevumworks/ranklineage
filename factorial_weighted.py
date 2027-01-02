"""Exact first/total sensitivities over a complete independent weighted discrete grid."""
import argparse
from collections import defaultdict
from fractions import Fraction
from math import prod
import hashlib
import json
from pathlib import Path
from factorial_sensitivity import validate, unique


def calculate(plan):
    if type(plan) is not dict or set(plan)!={"axes","rows"} or type(plan["axes"]) is not list:
        raise ValueError("invalid weighted plan")
    axes=[]; weights=[]
    for axis in plan["axes"]:
        if (type(axis) is not dict or set(axis)!={"name","levels","weights"}
            or type(axis["levels"]) is not list or type(axis["weights"]) is not list
            or len(axis["weights"])!=len(axis["levels"])
            or any(type(w) is not int or not 1<=w<=1000000 for w in axis["weights"])):
            raise ValueError("weights must be positive bounded integers in declared level order")
        axes.append(dict(name=axis["name"],levels=axis["levels"]))
        weights.append(axis["weights"])
    names,levels,values=validate(dict(axes=axes,rows=plan["rows"]))
    maps=[dict(zip(l,w)) for l,w in zip(levels,weights)]
    row_weight={k:prod(m[v] for m,v in zip(maps,k)) for k in values}
    mass=prod(map(sum,weights))
    moment=sum(row_weight[k]*v for k,v in values.items())
    centered={k:mass*v-moment for k,v in values.items()}
    energy=sum(row_weight[k]*v*v for k,v in centered.items())
    if not energy:raise ValueError("constant output has undefined indices")
    result=[]
    for i,name in enumerate(names):
        first_sum=defaultdict(int);first_mass=defaultdict(int)
        other_sum=defaultdict(int);other_mass=defaultdict(int)
        for k,c in centered.items():
            w=row_weight[k]
            first_sum[k[i]]+=w*c;first_mass[k[i]]+=w
            rest=k[:i]+k[i+1:]
            other_sum[rest]+=w*c;other_mass[rest]+=w
        first=sum(Fraction(v*v,first_mass[x]) for x,v in first_sum.items())/energy
        total=1-sum(Fraction(v*v,other_mass[x]) for x,v in other_sum.items())/energy
        result.append(dict(axis=name,first=str(first),total=str(total)))
    return dict(distribution="weighted-independent-discrete",rows=len(values),indices=result)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("--sha256",required=True)
    a=p.parse_args()
    with a.plan.open("rb") as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.sha256:
        raise ValueError("approved plan pin mismatch")
    print(json.dumps({"plan_sha256":a.sha256,**calculate(json.loads(raw,object_pairs_hook=unique))},indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
