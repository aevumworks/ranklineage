"""Exact full-roster binary-accuracy bounds with explicit missing observations."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def unique(pairs):
    obj={}
    for k,v in pairs:
        if k in obj: raise ValueError("duplicate JSON property")
        obj[k]=v
    return obj


def assess(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=100000:
        raise ValueError("expected a declared nonempty roster, at most 100000 rows")
    seen=set()
    observed={"a":0,"b":0};correct={"a":0,"b":0}
    shared=0;shared_hits={"a":0,"b":0}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","a","b"}:
            raise ValueError("expected id, a and b in every declared row")
        key=row["id"]
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError("missing or duplicate task id")
        seen.add(key)
        for model in ("a","b"):
            v=row[model]
            if v is not None and type(v) is not bool:
                raise ValueError("expected true, false or null correctness")
            if v is not None:
                observed[model]+=1;correct[model]+=int(v)
        if row["a"] is not None and row["b"] is not None:
            shared+=1
            for model in ("a","b"):shared_hits[model]+=int(row[model])
    n=len(rows)
    missing={m:n-observed[m] for m in observed}
    lower=correct["a"]-correct["b"]-missing["b"]
    upper=correct["a"]+missing["a"]-correct["b"]
    possible=[]
    if lower<0:possible.append("b_ahead")
    if lower<=0<=upper:possible.append("tie")
    if upper>0:possible.append("a_ahead")
    def ratio(k,total):return str(Fraction(k,total)) if total else None
    return {"declared_count":n,"observed":observed,"missing":missing,"correct":correct,
            "available_case_accuracy":{m:ratio(correct[m],observed[m]) for m in observed},
            "shared_count":shared,"shared_case_accuracy":{m:ratio(shared_hits[m],shared) for m in observed},
            "full_roster_accuracy_bounds":{m:[ratio(correct[m],n),ratio(correct[m]+missing[m],n)] for m in observed},
            "full_roster_difference_a_minus_b":[ratio(lower,n),ratio(upper,n)],
            "possible_full_roster_orders":possible}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows",type=Path);a=p.parse_args()
    try:
        if a.rows.stat().st_size>8*1024*1024:raise ValueError("reference exceeds 8 MiB")
        result=assess(json.loads(a.rows.read_text(encoding="utf-8"),object_pairs_hook=unique))
    except (ValueError,OSError,RecursionError) as exc:
        p.error(str(exc))
    print(json.dumps(result,indent=2,sort_keys=True));return 0


if __name__=="__main__":
    raise SystemExit(main())
