"""Verify trailing rolling variance against exact integer-input window statistics."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

def expected(values,window,min_periods,ddof):
    if not isinstance(values,list) or not 1<=len(values)<=10000:
        raise ValueError("bounded input")
    if any(x is not None and (type(x) is not int or abs(x)>10**9) for x in values):
        raise ValueError("integer or missing input")
    if any(type(v) is not int for v in (window,min_periods,ddof)) or not 1<=min_periods<=window<=10000 or not 0<=ddof<=window:
        raise ValueError("window specification")
    n=total=squares=0
    out=[]
    for i,x in enumerate(values):
        if x is not None: n+=1;total+=x;squares+=x*x
        if i>=window and (old:=values[i-window]) is not None:
            n-=1;total-=old;squares-=old*old
        out.append(Fraction(n*squares-total*total,n*(n-ddof)) if n>=min_periods and n>ddof else None)
    return out

def review(plan,observed):
    if set(plan)!={"values","window","min_periods","ddof"}:raise ValueError("plan fields")
    exp=expected(**plan)
    if not isinstance(observed,list) or len(observed)!=len(exp):
        raise ValueError("output roster")
    differences=[]
    for i,(a,b) in enumerate(zip(exp,observed)):
        if b is not None and (type(b) not in (int,float) or not math.isfinite(b)):
            raise ValueError("finite output or null")
        if a is None or b is None:
            match=a is None and b is None
        else:
            # Fixed numerical comparison with both absolute and relative allowance.
            match=abs(Fraction(b)-a)<=max(Fraction(1,10**12),abs(a)/10**12)
        if not match:
            differences.append({"index":i,"expected":None if a is None else str(a),"observed":b})
    return {"match":not differences,"differences":differences,"window_count":len(exp)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        with a.plan.open("rb") as f: raw=f.read(512*1024+1)
        if len(raw)>512*1024 or hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        with a.observed.open("rb") as f: out=f.read(512*1024+1)
        if len(out)>512*1024:raise ValueError("output budget")
        result=review(json.loads(raw),json.loads(out))
    except (ValueError,TypeError,ArithmeticError,OSError):p.exit(2,"variance evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["match"])
if __name__=="__main__":raise SystemExit(main())
