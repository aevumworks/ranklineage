"""Review selected queue work and proposed user bookkeeping under one explicit policy."""
import argparse
import hashlib
import json
from pathlib import Path


def integer(x):return type(x) is int and 0<=x<2**63

def ids(value,limit):
    if type(value) is not list or len(value)>limit or any(not integer(x) for x in value) or len(set(value))!=len(value):
        raise ValueError("bounded unique integer IDs")
    return value

def review(plan,actual):
    if type(plan) is not dict or set(plan)!={"listed_users","links","max_links","policy"}:
        raise ValueError("explicit queue contract")
    if type(actual) is not dict or set(actual)!={"picked_ids","user_ids"}:
        raise ValueError("explicit selected links and proposed user IDs")
    listed=ids(plan["listed_users"],10000);limit=plan["max_links"];policy=plan["policy"]
    if type(limit) is not int or not 1<=limit<=10000 or policy not in ("picked_owners","listed_users"):
        raise ValueError("bounded queue and bookkeeping policy")
    if type(plan["links"]) is not list or len(plan["links"])>100000:raise ValueError("link roster budget")
    owners={}
    for row in plan["links"]:
        if type(row) is not dict or set(row)!={"id","owner"} or not integer(row["id"]) or not integer(row["owner"]) or row["id"] in owners:
            raise ValueError("unique explicit link owner")
        owners[row["id"]]=row["owner"]
    picked=ids(actual["picked_ids"],10000);users=ids(actual["user_ids"],10000)
    listed=set(listed)
    unknown=[x for x in picked if x not in owners]
    outside=[x for x in picked if x in owners and owners[x] not in listed]
    selected={owners[x] for x in picked if x in owners}
    required=selected if policy=="picked_owners" else listed
    missing=sorted(required-set(users));unexpected=sorted(set(users)-required)
    return {"matched":not (unknown or outside or missing or unexpected or len(picked)>limit),
            "unknown_links":unknown,"outside_listed_links":outside,"exceeds_limit":len(picked)>limit,
            "selected_owners":sorted(selected),"missing_user_ids":missing,"unexpected_user_ids":unexpected,
            "policy":policy}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("actual",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:raw=f.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError("byte budget")
        return raw
    def unique(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError("duplicate key")
            r[k]=v
        return r
    def invalid(_):raise ValueError("invalid number")
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        load=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=invalid)
        result=review(load(raw),load(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"queue ownership unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])


if __name__=="__main__":raise SystemExit(main())
