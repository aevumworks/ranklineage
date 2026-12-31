"""Dependency-free receipt for a pinned parameter-grid lookup roster."""
import argparse,hashlib,json
from pathlib import Path
from parameter_grid_receipt import grid_size,review
MAX_BYTES=2*1024*1024
MAX_QUERIES=4096

def read(path):
    with Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("JSON byte budget")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("duplicate JSON member")
            result[k]=v
        return result
    return raw,json.loads(raw.decode("utf-8"),object_pairs_hook=unique)

def identity(row,keys):
    if type(row) is not dict or set(row)!=keys or type(row["id"]) is not str or not 1<=len(row["id"])<=256:raise ValueError("invalid row identity")
    return row["id"]

def compare(plan,observed):
    if type(plan) is not dict or set(plan)!={"grid","queries"} or type(plan["queries"]) is not list or len(plan["queries"])>MAX_QUERIES:
        raise ValueError("invalid bounded grid plan")
    size=grid_size(plan["grid"])
    wanted={}
    for row in plan["queries"]:
        id=identity(row,{"id","index"})
        if id in wanted or type(row["index"]) is not int:raise ValueError("duplicate query or invalid index")
        wanted[id]=row["index"]
    if type(observed) is not list or len(observed)>MAX_QUERIES:raise ValueError("invalid bounded observations")
    actual={}
    for row in observed:
        id=identity(row,{"id","status","value"})
        if id in actual:raise ValueError("duplicate output identity")
        if row["status"]=="returned":
            if type(row["value"]) is not dict or any(type(k) is not str or type(v) not in (str,int,bool,type(None)) for k,v in row["value"].items()):
                raise ValueError("invalid parameter output")
        elif row["status"]!="out-of-range" or row["value"] is not None:
            raise ValueError("invalid lookup outcome")
        actual[id]={"status":row["status"],"value":row["value"]}
    missing=sorted(wanted.keys()-actual.keys());extra=sorted(actual.keys()-wanted.keys())
    changed=[id for id in sorted(wanted.keys()&actual.keys()) if not review(plan["grid"],wanted[id],actual[id])["accepted"]]
    return {"accepted":not(missing or extra or changed),"grid_size":size,
            "expected_queries":len(wanted),"observed_queries":len(actual),
            "missing_ids":missing,"extra_ids":extra,"changed_ids":changed}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("observed");p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw,plan=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("approved plan pin")
        _,obs=read(a.observed);result=compare(plan,obs)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"parameter-grid evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["accepted"])
if __name__=="__main__":raise SystemExit(main())
