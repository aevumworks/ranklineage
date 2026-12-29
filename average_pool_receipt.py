"""Exact 1D average pooling reference: declared zero padding vs ceil-only extension."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from nullable_topk_receipt import _read

MAX_INPUT=100000

def windows(p):
    if type(p) is not dict or set(p)!={"values","kernel","stride","pads","ceil_mode","count_include_pad"}:
        raise ValueError("explicit 1D policy")
    values,k,s,pads,ceil,include=(p[x] for x in ("values","kernel","stride","pads","ceil_mode","count_include_pad"))
    if (type(values) is not list or not 1<=len(values)<=MAX_INPUT or
        any(type(x) is not int or not -(2**24)<=x<=2**24 for x in values) or
        type(k) is not int or not 1<=k<=1024 or type(s) is not int or not 1<=s<=1024 or
        type(pads) is not list or len(pads)!=2 or any(type(x) is not int or not 0<=x<k for x in pads)
        or type(ceil) is not bool or type(include) is not bool):
        raise ValueError("bounded integer input and explicit pooling parameters")
    n=len(values);left,right=pads
    span=n+left+right-k
    count=(span+s-1)//s+1 if ceil else span//s+1
    if count<1 or count>MAX_INPUT:raise ValueError("nonempty output required")
    prefix=[0]
    for value in values:prefix.append(prefix[-1]+value)
    out=[]
    for i in range(count):
        start=i*s-left
        if start>=n:break
        stop=start+k
        real_lo=max(start,0);real_hi=min(stop,n)
        valid=max(0,real_hi-real_lo)
        if not valid:raise ValueError("empty pooling window")
        declared=min(stop,n+right)-max(start,-left)
        denominator=declared if include else valid
        total=prefix[real_hi]-prefix[real_lo]
        q=Fraction(total,denominator)
        out.append({"index":i,"valid_elements":valid,"declared_elements":declared,
                    "denominator":denominator,"value_numerator":q.numerator,"value_denominator":q.denominator})
    if not out:raise ValueError("no pooling windows")
    return out

def review(p,observed):
    expected=windows(p)
    # Exact rational observations as numerator/denominator pairs: no ignored float tolerances.
    if type(observed) is not list or len(observed)>MAX_INPUT:raise ValueError("observed vector")
    fractions=[]
    for row in observed:
        if (type(row) is not list or len(row)!=2 or type(row[0]) is not int or type(row[1]) is not int
            or not -(2**63)<=row[0]<=2**63-1 or not 1<=row[1]<=2**63-1):
            raise ValueError("exact observed rational pair")
        fractions.append(Fraction(*row))
    diffs=[i for i,(x,y) in enumerate(zip(expected,fractions)) if Fraction(x["value_numerator"],x["value_denominator"])!=y]
    return {"matched":len(expected)==len(fractions) and not diffs,"expected_count":len(expected),
            "observed_count":len(fractions),"different_indexes":diffs,"window_denominators":[x["denominator"] for x in expected]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        _,obs=_read(a.observed);r=review(plan,obs)
    except (ValueError,OSError,TypeError,RecursionError):p.exit(2,"pooling evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
