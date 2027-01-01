"""Audit actual saved train/test IDs against approved time and label-availability evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

LIMIT=16*1024*1024
MAX_ROWS=100000
MAX_FOLDS=256


def decode(raw):
    if len(raw)>LIMIT:raise ValueError("bounded input required")
    def pairs(items):
        out={}
        for k,v in items:
            if k in out:raise ValueError("duplicate key")
            out[k]=v
        return out
    data=json.loads(raw,object_pairs_hook=pairs)
    if type(data) is not dict:raise ValueError("object required")
    return data


def integer(value):
    if type(value) is not int or abs(value)>2**63-1:raise ValueError("bounded integer tick required")
    return value


def identifier(value):
    if type(value) is not str or not value or len(value)>256:raise ValueError("sample ID required")
    return value


def roster(approval):
    if set(approval)!={"schema","rows","minimum_gap_ticks"} or approval["schema"]!="temporal-split-v1":raise ValueError("explicit temporal plan required")
    gap=integer(approval["minimum_gap_ticks"])
    if gap<0:raise ValueError("nonnegative gap required")
    rows=approval["rows"]
    if type(rows) is not list or not 1<=len(rows)<=MAX_ROWS:raise ValueError("bounded roster required")
    result={}
    for r in rows:
        if type(r) is not dict or set(r)!={"id","prediction_tick","label_available_tick"}:raise ValueError("explicit evidence row required")
        sid=identifier(r["id"])
        t=integer(r["prediction_tick"]);a=integer(r["label_available_tick"])
        if sid in result or a<t:raise ValueError("invalid sample/time identity")
        result[sid]=(t,a)
    return result,gap


def assess(approved,splits,pin):
    if hashlib.sha256(approved).hexdigest()!=pin:raise ValueError("approved temporal evidence digest differs")
    rows,gap=roster(decode(approved));s=decode(splits)
    if set(s)!={"schema","folds"} or s["schema"]!="temporal-folds-v1":raise ValueError("explicit fold list required")
    folds=s["folds"]
    if type(folds) is not list or not 1<=len(folds)<=MAX_FOLDS:raise ValueError("bounded fold list required")
    out=[];seen=set()
    for f in folds:
        if type(f) is not dict or set(f)!={"id","train","test"}:raise ValueError("explicit fold required")
        name=identifier(f["id"])
        if name in seen:raise ValueError("duplicate fold ID")
        seen.add(name)
        a,b=f["train"],f["test"]
        if any(type(x) is not list or not 1<=len(x)<=MAX_ROWS for x in (a,b)):raise ValueError("nonempty train/test memberships required")
        for ids in (a,b):
            for x in ids:identifier(x)
            if len(set(ids))!=len(ids) or any(x not in rows for x in ids):raise ValueError("ambiguous or unknown sample ID")
        horizon=min(rows[x][0] for x in b)
        cutoff=horizon-gap
        overlaps=len(set(a)&set(b))
        future=sum(rows[x][0]>=horizon for x in a)
        unavailable=sum(rows[x][1]>=cutoff for x in a)
        out.append({"fold":name,"train_rows":len(a),"test_rows":len(b),"overlapping_ids":overlaps,
                    "same_or_future_prediction_rows":future,"late_label_rows":unavailable,
                    "matches":not (overlaps or future or unavailable)})
    matches=all(x["matches"] for x in out)
    return {"matches":matches,"status":"match" if matches else "mismatch","folds":out,
            "scope":"strict label availability before earliest test prediction minus approved tick gap; not a model score or comprehensive leakage proof"}


def bounded(path):
    with Path(path).open("rb") as f:return f.read(LIMIT+1)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("folds",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=assess(bounded(a.approved),bounded(a.folds),a.require_approved_sha256)
    except (OSError,ValueError,TypeError,KeyError,RecursionError,OverflowError):
        print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r["matches"])


if __name__=="__main__":raise SystemExit(main())
