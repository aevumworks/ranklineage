"""One pinned acceptance plan for rolling variance, labeled covariance, and permutation audits."""
import argparse
import hashlib
import json
from pathlib import Path
from rolling_variance_receipt import review as variance
from labeled_covariance_receipt import review as covariance
from grouped_permutation_receipt import audit

def permutation(plan,observed):
    if not isinstance(plan,dict) or set(plan)!={"groups","labels"}:raise ValueError("permutation fields")
    return audit(plan["groups"],plan["labels"],observed)

CHECKS={"rolling_variance":variance,"labeled_covariance":covariance,"grouped_permutation":permutation}

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON field")
        out[k]=v
    return out

def roster(rows,fields):
    if not isinstance(rows,list) or not 1<=len(rows)<=128:raise ValueError("bounded batch roster")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!=fields:raise ValueError("roster fields")
        k=row["id"]
        if not isinstance(k,str) or not 1<=len(k)<=128 or k in result:raise ValueError("duplicate or invalid ID")
        result[k]=row
    return result

def review(plan,observations):
    plans=roster(plan,{"id","kind","plan"})
    actual=roster(observations,{"id","observed"}) if observations else {}
    if not isinstance(observations,list):raise ValueError("observation roster")
    if any(not isinstance(r["kind"],str) or r["kind"] not in CHECKS for r in plans.values()):raise ValueError("unknown receipt kind")
    rows=[]
    for key,r in plans.items():
        entry={"id":key,"kind":r["kind"]}
        if key not in actual:
            entry["status"]="missing"
        else:
            try:
                result=CHECKS[r["kind"]](r["plan"],actual[key]["observed"])
                entry.update(status="match" if result["match"] else "mismatch",receipt=result)
            except (ValueError,TypeError,KeyError,ArithmeticError):
                entry["status"]="unavailable"
        rows.append(entry)
    extra=[k for k in actual if k not in plans]
    return {"match":not extra and all(r["status"]=="match" for r in rows),
            "unavailable":any(r["status"] in ("missing","unavailable") for r in rows),
            "extra_ids":extra,"results":rows}

def read(path,limit):
    with path.open("rb") as f:raw=f.read(limit+1)
    if len(raw)>limit:raise ValueError("input budget")
    return raw

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:
        raw=read(a.plan,16*1024*1024)
        if hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.observed,32*1024*1024),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,ArithmeticError,KeyError):p.exit(2,"batch evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return 2 if result["unavailable"] else int(not result["match"])
if __name__=="__main__":raise SystemExit(main())
