"""Compare exact sensitivity ordering under approved independent prior scenarios."""
import argparse
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path
from factorial_sensitivity import validate,unique
from factorial_weighted import calculate


def relation(a,b):
    return "gt" if a>b else "lt" if a<b else "tie"


def compare(plan):
    if (type(plan) is not dict or set(plan)!={"axes","rows","priors"}
        or type(plan["priors"]) is not list or not 2<=len(plan["priors"])<=32):
        raise ValueError("invalid explicit prior roster")
    names,levels,_=validate(dict(axes=plan["axes"],rows=plan["rows"]))
    if len(names)>12:raise ValueError("factor limit")
    seen=set();results=[]
    for prior in plan["priors"]:
        if (type(prior) is not dict or set(prior)!={"id","weights"}
            or type(prior["id"]) is not str or not prior["id"] or prior["id"] in seen
            or type(prior["weights"]) is not dict or set(prior["weights"])!=set(names)):
            raise ValueError("invalid prior identity or factor roster")
        seen.add(prior["id"])
        axes=[dict(name=n,levels=l,weights=prior["weights"][n]) for n,l in zip(names,levels)]
        result=calculate(dict(axes=axes,rows=plan["rows"]))
        results.append(dict(id=prior["id"],indices=result["indices"]))
    pairs=[]
    for metric in ("first","total"):
        for i,j in combinations(range(len(names)),2):
            states=[]
            for p in results:
                a,b=[Fraction(p["indices"][k][metric]) for k in (i,j)]
                states.append(dict(prior=p["id"],relation=relation(a,b)))
            classes={s["relation"] for s in states}
            status="strict-reversal" if {"gt","lt"}<=classes else "tie-sensitive" if len(classes)>1 else "invariant"
            pairs.append(dict(metric=metric,left=names[i],right=names[j],status=status,relations=states))
    return dict(distribution="weighted-independent-discrete",rows=len(plan["rows"]),priors=results,pairs=pairs)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("--sha256",required=True)
    a=p.parse_args()
    try:
        with a.plan.open("rb") as f:raw=f.read(2*1024*1024+1)
        if len(raw)>2*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.sha256:
            raise ValueError("approved plan pin mismatch")
        report=compare(json.loads(raw,object_pairs_hook=unique))
    except (ValueError,TypeError,KeyError,OSError) as exc:
        print(json.dumps({"accepted":False,"error":str(exc)}))
        return 2
    print(json.dumps({"accepted":True,"plan_sha256":a.sha256,**report},ensure_ascii=False,indent=2))
    return 0

if __name__=="__main__":raise SystemExit(main())
