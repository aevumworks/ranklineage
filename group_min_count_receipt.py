"""Verify exact grouped integral extrema and ordered first/last under a pinned min_count."""
import argparse
import hashlib
import json
from pathlib import Path

MAX_BYTES=4*1024*1024
MAX_ROWS=100000
MAX_GROUPS=10000
AGG=("min","max","min_max","first","last","first_last")

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def forbidden(_):
    raise ValueError("non-integral JSON number")

def parse_integer(token):
    if len(token)>20:raise ValueError("integer token budget")
    value=int(token)
    if not integer(value):raise ValueError("signed int64 required")
    return value

def load(raw):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_BYTES:
        raise ValueError("bounded JSON bytes required")
    return json.loads(raw,object_pairs_hook=unique,parse_float=forbidden,parse_constant=forbidden,parse_int=parse_integer)

def integer(v):
    return type(v) is int and -(2**63)<=v<2**63

def expected(plan):
    if type(plan) is not dict or set(plan)!={"rows","min_count","skip_nulls"} or plan["skip_nulls"] is not True:
        raise ValueError("explicit ordered integral input and skip_nulls=true required")
    limit=plan["min_count"]
    rows=plan["rows"]
    if type(limit) is not int or not 0<=limit<=MAX_ROWS or type(rows) is not list or not 0<len(rows)<=MAX_ROWS:
        raise ValueError("bounded rows/min_count required")
    groups={}
    for row in rows:
        if type(row) is not list or len(row)!=2 or type(row[0]) is not str or not row[0] or len(row[0])>1024:
            raise ValueError("literal nonempty string group identity required")
        k,v=row
        if v is not None and not integer(v):
            raise ValueError("signed int64 or null only")
        group=groups.get(k)
        if group is None:
            group=groups[k]=[0,None,None,None,None]
            if len(groups)>MAX_GROUPS:raise ValueError("group budget")
        if v is not None:
            if not group[0]:
                group[1]=group[2]=group[3]=v
            else:
                if v<group[1]:group[1]=v
                if v>group[2]:group[2]=v
            group[0]+=1
            group[4]=v
    # Replace each accumulator in place, preserving source group order
    # while retaining only count/min/max/first/last for each group.
    for k,(count,lo,hi,first,last) in groups.items():
        if not count or count<limit:lo=hi=first=last=None
        groups[k]={"count":count,"min":lo,"max":hi,"min_max":{"min":lo,"max":hi},
                   "first":first,"last":last,"first_last":{"first":first,"last":last}}
    return groups

def same(a,b):
    if type(a) is not type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    return a==b

def review(approved,observed,pin):
    if sha(approved)!=pin:raise ValueError("approved plan digest")
    wanted=expected(load(approved))
    actual=load(observed)
    if type(actual) is not list or len(actual)>MAX_GROUPS:
        raise ValueError("bounded aggregate row list required")
    by_key={}
    for row in actual:
        if type(row) is not dict or set(row)!={"group","count",*AGG} or type(row["group"]) is not str or row["group"] in by_key:
            raise ValueError("duplicate group or invalid aggregate row")
        by_key[row["group"]]=row
    differences=[]
    for k,fields in wanted.items():
        if k not in by_key:continue
        for field,v in fields.items():
            if not same(v,by_key[k][field]):
                differences.append({"group":k,"field":field})
    missing=sorted(wanted.keys()-by_key.keys())
    extra=sorted(by_key.keys()-wanted.keys())
    return {"matched":not(missing or extra or differences),"approved_sha256":pin,
            "observed_sha256":sha(observed),"groups":len(wanted),"missing_groups":missing,
            "extra_groups":extra,"different_fields":differences}

def read(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True)
    a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (ValueError,OSError,UnicodeError,RecursionError):p.exit(2,"group aggregate evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return int(not r["matched"])

if __name__=="__main__":raise SystemExit(main())
