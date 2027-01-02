"""Exact first and total Sobol indices for an approved complete uniform factorial."""
import argparse
from collections import defaultdict
from fractions import Fraction
import hashlib
import json
from math import prod
from pathlib import Path


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def validate(plan):
    if (type(plan) is not dict or set(plan)!={"axes","rows"} or
        type(plan["axes"]) is not list or not 1<=len(plan["axes"])<=12):
        raise ValueError("invalid factorial plan")
    levels=[]
    names=[]
    for axis in plan["axes"]:
        if (type(axis) is not dict or set(axis)!={"name","levels"}
            or type(axis["name"]) is not str or not axis["name"]
            or type(axis["levels"]) is not list or not 2<=len(axis["levels"])<=64
            or any(type(x) is not str or not x for x in axis["levels"])
            or len(set(axis["levels"]))!=len(axis["levels"])):
            raise ValueError("invalid axis")
        names.append(axis["name"]);levels.append(axis["levels"])
    n=prod(map(len,levels))
    if len(set(names))!=len(names) or n>4096 or type(plan["rows"]) is not list or len(plan["rows"])!=n:
        raise ValueError("factorial roster incomplete or exceeds limit")
    values={}
    for row in plan["rows"]:
        if (type(row) is not dict or set(row)!={"levels","value"}
            or type(row["levels"]) is not list or len(row["levels"])!=len(levels)
            or any(type(v) is not str or v not in levels[i] for i,v in enumerate(row["levels"]))
            or type(row["value"]) is not int or row["value"].bit_length()>256):
            raise ValueError("invalid row")
        key=tuple(row["levels"])
        if key in values:raise ValueError("duplicate factorial row")
        values[key]=row["value"]
    return names,levels,values


def calculate(plan):
    names,levels,values=validate(plan)
    n=len(values)
    # Compact integer centered values cancel the common normalization.
    total=sum(values.values())
    centered={k:n*v-total for k,v in values.items()}
    energy=sum(v*v for v in centered.values())
    if not energy:raise ValueError("constant output has undefined indices")
    result=[]
    for i,name in enumerate(names):
        one=defaultdict(int);other=defaultdict(int)
        for k,v in centered.items():
            one[k[i]]+=v
            other[k[:i]+k[i+1:]]+=v
        first=Fraction(sum(v*v for v in one.values()),(n//len(levels[i]))*energy)
        total_effect=1-Fraction(sum(v*v for v in other.values()),len(levels[i])*energy)
        result.append({"axis":name,"first":str(first),"total":str(total_effect)})
    return {"distribution":"uniform-independent-discrete","rows":n,"indices":result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("--sha256",required=True)
    a=p.parse_args()
    with a.plan.open("rb") as f:
        raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.sha256:
        raise ValueError("approved plan pin mismatch")
    print(json.dumps({"plan_sha256":a.sha256,**calculate(json.loads(raw,object_pairs_hook=unique))},indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
