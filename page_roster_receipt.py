"""Verify actual page identity, size, order and declared total against a pinned roster."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

MAX_BYTES=8*1024*1024
MAX_IDS=100000

def ids(value):
    if not isinstance(value,list) or len(value)>MAX_IDS or any(not isinstance(v,str) or not 1<=len(v)<=128 for v in value):
        raise ValueError("bounded string identity roster required")
    return value

def inspect(plan,delivery):
    if not isinstance(plan,dict) or set(plan)!={"ids","limit"}:
        raise ValueError("plan keys")
    expected=ids(plan["ids"]);limit=plan["limit"]
    if len(set(expected))!=len(expected) or type(limit)!=int or not 1<=limit<=10000:
        raise ValueError("unique approved IDs and positive limit required")
    if not isinstance(delivery,list) or len(delivery)>MAX_IDS:
        raise ValueError("bounded pages required")
    want=set(range(0,len(expected),limit)) or {0}
    seen=set();count=Counter();different=[];bad_total=[];extra=[]
    total_rows=0
    for page in delivery:
        if not isinstance(page,dict) or set(page)!={"offset","total","ids"}:
            raise ValueError("page keys")
        off=page["offset"];total=page["total"];observed=ids(page["ids"])
        if type(off)!=int or off<0 or type(total)!=int or total<0 or off in seen:
            raise ValueError("invalid or repeated offset")
        total_rows+=len(observed)
        if total_rows>MAX_IDS:raise ValueError("delivered identity budget")
        seen.add(off);count.update(observed)
        if off not in want:extra.append(off)
        if observed!=expected[off:off+limit] or off not in want:different.append(off)
        if total!=len(expected):bad_total.append(off)
    missing_offsets=sorted(want-seen)
    missing=[v for v in expected if count[v]==0]
    duplicate=sorted(v for v,n in count.items() if n>1)
    unexpected=sorted(set(count)-set(expected))
    return {"matched":not any([missing_offsets,different,bad_total,extra,missing,duplicate,unexpected]),
            "expected_total":len(expected),"delivered_rows":total_rows,
            "missing_offsets":missing_offsets,"different_offsets":sorted(different),
            "bad_total_offsets":sorted(bad_total),"extra_offsets":sorted(extra),
            "missing_ids":missing,"duplicate_ids":duplicate,"unexpected_ids":unexpected}

def read(path):
    with path.open("rb") as f: b=f.read(MAX_BYTES+1)
    if len(b)>MAX_BYTES:raise ValueError("file budget")
    return b

def unique_object(pairs):
    result={}
    for name,value in pairs:
        if name in result:raise ValueError("duplicate JSON member")
        result[name]=value
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("delivery",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        plan=read(a.plan);data=read(a.delivery)
        if hashlib.sha256(plan).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        result=inspect(json.loads(plan,object_pairs_hook=unique_object),json.loads(data,object_pairs_hook=unique_object))
    except (OSError,ValueError,UnicodeError):
        p.exit(2,"Page roster evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
