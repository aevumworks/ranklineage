"""Qualify a declared complete result-object roster against an approved policy."""
import argparse
import hashlib
import json
from pathlib import Path
import re

MAX_BYTES=512*1024
HEX=re.compile(r"[0-9a-f]{64}\Z")
OPAQUE=re.compile(r"[A-Za-z0-9_-]{1,128}\Z")

def sha(raw):return hashlib.sha256(raw).hexdigest()
def pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError("duplicate JSON member")
        out[k]=v
    return out
def decode(raw):
    if len(raw)>MAX_BYTES:raise ValueError("byte budget")
    return json.loads(raw.decode("utf8"),object_pairs_hook=pairs)
def read(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)
def opaque(s):return isinstance(s,str) and OPAQUE.fullmatch(s)
def number(n):return type(n)==int and 0<=n<=10**9
def boolean(n):return type(n)==bool

def review(plan_raw,observation_raw,pin):
    if sha(plan_raw)!=pin:raise ValueError("approved plan pin")
    plan=decode(plan_raw);obs=decode(observation_raw)
    if (not isinstance(plan,dict) or set(plan)!={"run_id","target_sha256","policy","before_non_eval_count"}
        or not opaque(plan["run_id"]) or not isinstance(plan["target_sha256"],str) or not HEX.fullmatch(plan["target_sha256"])
        or plan["policy"] not in ("exactly_one","any_complete") or not number(plan["before_non_eval_count"])):
        raise ValueError("explicit evaluation policy")
    if (not isinstance(obs,dict) or set(obs)!={"run_id","target_sha256","snapshot_id","coverage_complete","ui_used","after_non_eval_count","matches"}
        or obs["run_id"]!=plan["run_id"] or obs["target_sha256"]!=plan["target_sha256"]
        or not opaque(obs["snapshot_id"]) or obs["coverage_complete"] is not True
        or not boolean(obs["ui_used"]) or not number(obs["after_non_eval_count"])
        or not isinstance(obs["matches"],list) or len(obs["matches"])>4096):
        raise ValueError("complete run-scoped observation required")
    complete=[];seen=set()
    for row in obs["matches"]:
        if (not isinstance(row,dict) or set(row)!={"object_id","has_a","has_b"} or not opaque(row["object_id"])
            or row["object_id"] in seen or not boolean(row["has_a"]) or not boolean(row["has_b"])):
            raise ValueError("unique object observation")
        seen.add(row["object_id"]);complete.append(row["has_a"] and row["has_b"])
    n=len(complete);good=sum(complete);count_equal=obs["after_non_eval_count"]==plan["before_non_eval_count"]
    guard=count_equal and obs["ui_used"]
    unique_ok=guard and n==good==1;any_ok=guard and good>0
    return {"matched":unique_ok if plan["policy"]=="exactly_one" else any_ok,"policy":plan["policy"],
            "approved_plan_sha256":pin,"observation_sha256":sha(observation_raw),
            "match_count":n,"complete_count":good,"ui_evidence":obs["ui_used"],"non_eval_count_equal":count_equal,
            "first_match_passed":guard and bool(complete and complete[0]),
            "first_match_order_sensitive":guard and 0<good<n,
            "exactly_one_passed":unique_ok,"any_complete_passed":any_ok,
            "scope":"declared complete exact-target object roster and explicit policy; count equality is not content integrity"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observation",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.plan),read(a.observation),a.require_plan_sha256)
    except (ValueError,TypeError,KeyError,OSError,RecursionError):p.exit(2,"object result evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
