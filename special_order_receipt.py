"""Exact ranking for explicit null, finite integer and signed infinity keys."""
import argparse
import hashlib
import heapq
import json
from pathlib import Path
from nullable_topk_receipt import _read,MAX_ROWS

def _validate(plan):
    if type(plan) is not dict or set(plan)!={"order","nulls","k","rows"}:
        raise ValueError("explicit order, null placement, quota and rows required")
    order,nulls,k,rows=(plan[x] for x in ("order","nulls","k","rows"))
    if (type(order) is not list or not 1<=len(order)<=8 or any(x not in ("asc","desc") for x in order)
        or type(nulls) is not list or len(nulls)!=len(order) or any(x not in ("first","last") for x in nulls)
        or type(k) is not int or not 1<=k<=MAX_ROWS or type(rows) is not list or not 1<=len(rows)<=MAX_ROWS):
        raise ValueError("unsupported rank policy")
    ids=set()
    for row in rows:
        if type(row) is not dict or set(row)!={"id","scores"}:raise ValueError("row")
        ident,values=row["id"],row["scores"]
        if type(ident) is not str or not 1<=len(ident)<=256 or ident in ids:raise ValueError("unique IDs")
        ids.add(ident)
        if type(values) is not list or len(values)!=len(order):raise ValueError("score shape")
        for value in values:
            if value is None or (type(value) is str and value in ("-inf","+inf")):continue
            if type(value) is not int or not -2**63<=value<=2**64-1:raise ValueError("exact score tokens")
    return order,nulls,k,rows,ids

def token(value,direction,null_position):
    # Distinct categories, never replace null with a numeric sentinel.
    if value is None:return (-1 if null_position=="first" else 3,0)
    category=0 if value=="-inf" else 2 if value=="+inf" else 1
    return (category if direction=="asc" else 2-category,
            (value if direction=="asc" else -value) if type(value) is int else 0)

def select(plan):
    order,nulls,k,rows,_=_validate(plan)
    def key(item):
        i,row=item
        return tuple(token(v,d,n) for v,d,n in zip(row["scores"],order,nulls))+(i,)
    return [row["id"] for _,row in heapq.nsmallest(k,enumerate(rows),key=key)]

def review(plan,observed):
    order,nulls,k,rows,ids=_validate(plan)
    if type(observed) is not list or len(observed)>MAX_ROWS or any(type(x) is not str or not 1<=len(x)<=256 for x in observed):
        raise ValueError("bounded observed IDs required")
    expected=select(plan); actual=set(observed);wanted=set(expected)
    return {"matched":expected==observed,"expected_rows":len(expected),"observed_rows":len(observed),
            "missing_expected_rows":len(wanted-actual),"unexpected_rows":len(actual-wanted),
            "unknown_rows":len(actual-ids),"duplicate_occurrences":len(observed)-len(actual),
            "wrong_order_positions":[i for i,(x,y) in enumerate(zip(expected,observed),1) if x!=y]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        _,observed=_read(a.observed)
        r=review(plan,observed)
    except (ValueError,TypeError,OSError,RecursionError,UnicodeError):
        p.exit(2,"special order evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
