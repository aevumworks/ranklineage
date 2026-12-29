"""Audit exact ordered top-k membership under an explicit nullable integer policy."""
import argparse
import hashlib
import heapq
import json
from pathlib import Path

MAX_BYTES=8*1024*1024
MAX_ROWS=100_000


def _validate(plan):
    if not isinstance(plan,dict) or set(plan)!={"order","k","rows"}:
        raise ValueError("explicit order, quota and rows required")
    order,k,rows=plan["order"],plan["k"],plan["rows"]
    if not isinstance(order,list) or not 1<=len(order)<=8 or any(v not in ("asc","desc") for v in order):
        raise ValueError("invalid ordering")
    if not isinstance(rows,list) or not 1<=len(rows)<=MAX_ROWS or type(k) is not int or not 1<=k<=MAX_ROWS:
        raise ValueError("bounded rows and positive quota required")
    ids=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","scores"}:
            raise ValueError("invalid row")
        ident,values=row["id"],row["scores"]
        if type(ident) is not str or not 1<=len(ident)<=256 or ident in ids:
            raise ValueError("unique bounded string IDs required")
        ids.add(ident)
        if not isinstance(values,list) or len(values)!=len(order) or any(
            v is not None and (type(v) is not int or not -2**63<=v<=2**64-1) for v in values):
            raise ValueError("literal bounded integer or null keys required")
    return order,k,rows,ids


def select(plan):
    """Return min(k,n) IDs; nulls last per key, source order breaks complete ties."""
    order,k,rows,_=_validate(plan)
    def key(indexed):
        i,row=indexed
        return tuple((v is None,0 if v is None else v if d=="asc" else -v)
                     for d,v in zip(order,row["scores"]))+(i,)
    return [row["id"] for _,row in heapq.nsmallest(k,enumerate(rows),key=key)]


def review(plan,observed):
    _,_,_,ids=_validate(plan)
    expected=select(plan)
    if not isinstance(observed,list) or len(observed)>MAX_ROWS or any(type(v) is not str or not 1<=len(v)<=256 for v in observed):
        raise ValueError("bounded ordered string IDs required")
    wanted=set(expected);seen=set(observed)
    wrong=[i for i,(a,b) in enumerate(zip(expected,observed),1) if a!=b]
    return {"matched":expected==observed,"expected_rows":len(expected),"observed_rows":len(observed),
            "missing_expected_rows":len(wanted-seen),"unexpected_rows":len(seen-wanted),
            "unknown_rows":len(seen-ids),"duplicate_occurrences":len(observed)-len(seen),
            "wrong_order_positions":wrong}


def _read(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("byte budget exceeded")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate JSON key")
            result[k]=v
        return result
    return raw,json.loads(raw.decode("utf-8"),object_pairs_hook=unique)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan digest mismatch")
        _,observed=_read(a.observed);report=review(plan,observed)
    except (OSError,ValueError,RecursionError) as exc:p.exit(2,f"Cannot verify: {type(exc).__name__}\n")
    print(json.dumps(report,sort_keys=True,indent=2))
    return 0 if report["matched"] else 1


if __name__=="__main__":raise SystemExit(main())
