"""Exact positive-weight covariance with a declared shared-label count correction."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

def mapping(rows,positive=False):
    if not isinstance(rows,list) or not 1<=len(rows)<=100000:raise ValueError("row budget")
    out={}
    for row in rows:
        if not isinstance(row,list) or len(row)!=2:raise ValueError("row pair")
        k,v=row
        if not isinstance(k,str) or not 1<=len(k)<=128 or k in out:raise ValueError("unique labels")
        if type(v) is not int or abs(v)>10**9 or (positive and v<=0):raise ValueError("integer values / positive weights")
        out[k]=v
    return out

def calculate(plan):
    if not isinstance(plan,dict) or set(plan)!={"x","y","weights","ddof"}:raise ValueError("plan fields")
    x,y,w=mapping(plan["x"]),mapping(plan["y"]),mapping(plan["weights"],True)
    d=plan["ddof"]
    if type(d) is not int or not 0<=d<=100000:raise ValueError("ddof")
    keys=[k for k in x if k in y and k in w]
    n=len(keys)
    if n<=d:raise ValueError("insufficient shared labels")
    s=sum(w[k] for k in keys)
    sx=sum(w[k]*x[k] for k in keys)
    sy=sum(w[k]*y[k] for k in keys)
    sxy=sum(w[k]*x[k]*y[k] for k in keys)
    value=Fraction(n*(s*sxy-sx*sy),(n-d)*s*s)
    return keys,value

def review(plan,observed):
    keys,value=calculate(plan)
    if type(observed) not in (int,float) or not math.isfinite(observed):raise ValueError("finite scalar")
    match=abs(Fraction(observed)-value)<=max(Fraction(1,10**12),abs(value)/10**12)
    return {"match":match,"shared_labels":keys,"shared_count":len(keys),"expected":str(value),"observed":observed}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=float);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f: raw=f.read(16*1024*1024+1)
        if len(raw)>16*1024*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        r=review(json.loads(raw),a.observed)
    except (ValueError,TypeError,ArithmeticError,OSError):p.exit(2,"covariance evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["match"])
if __name__=="__main__":raise SystemExit(main())
