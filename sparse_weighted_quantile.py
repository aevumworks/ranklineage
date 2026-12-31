"""Exact sparse-column inverse-CDF quantiles from integer weights, without densifying."""
import argparse
from bisect import bisect_left
from collections import defaultdict
import hashlib
import json
from pathlib import Path
from nullable_topk_receipt import _read

MAX_ROWS=100000
MAX_COLUMNS=64
MAX_ENTRIES=200000
MAX_WEIGHT=2**31-1


def quantiles(plan):
    if type(plan) is not dict or set(plan)!={"weights","columns","probabilities","implicit_zero_policy"}:
        raise ValueError("explicit sparse weighted plan required")
    weights,cols,qs,policy=(plan[k] for k in ("weights","columns","probabilities","implicit_zero_policy"))
    if (type(weights) is not list or not 1<=len(weights)<=MAX_ROWS or
        any(type(w) is not int or not 0<=w<=MAX_WEIGHT for w in weights) or
        type(cols) is not list or not 1<=len(cols)<=MAX_COLUMNS or
        type(qs) is not list or not 1<=len(qs)<=128 or policy not in ("include","ignore")):
        raise ValueError("bounded source and explicit policy")
    for q in qs:
        if (type(q) is not list or len(q)!=2 or any(type(v) is not int for v in q)
                or not 0<=q[0]<=q[1]<=10**9 or q[1]==0):
            raise ValueError("rational probability")
    total=sum(weights)
    count=0;results=[]
    for col in cols:
        if type(col) is not list:raise ValueError("explicit coordinate list")
        count+=len(col)
        if count>MAX_ENTRIES:raise ValueError("coordinate budget")
        seen=set();mass=defaultdict(int);stored_weight=0
        for entry in col:
            if type(entry) is not list or len(entry)!=2:
                raise ValueError("coordinate pair")
            i,v=entry
            if (type(i) is not int or not 0<=i<len(weights) or i in seen or
                type(v) is not int or not -(2**53)<=v<=2**53):
                raise ValueError("unique row index and exact bounded integer")
            seen.add(i);w=weights[i];stored_weight+=w
            if w:mass[v]+=w
        if policy=="include" and total>stored_weight:mass[0]+=total-stored_weight
        if not mass:
            results.append(None);continue
        ordered=sorted(mass)
        cumulative=[];acc=0
        for v in ordered:
            acc+=mass[v];cumulative.append(acc)
        results.append([ordered[bisect_left(cumulative,max(1,(a*acc+b-1)//b))] for a,b in qs])
    return {"scope":"exact_sparse_integer_inverse_cdf","implicit_zero_policy":policy,"quantiles":results}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved pin")
        r=quantiles(plan)
    except (ValueError,TypeError,OSError,OverflowError,RecursionError,UnicodeError):
        p.exit(2,"sparse quantile evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
