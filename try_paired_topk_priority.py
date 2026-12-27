"""Recompute all 30 paired top-k bounds from frozen real integer vote tables."""
import argparse
import hashlib
import itertools
import json
from fractions import Fraction
from pathlib import Path

from paired_topk_priority_receipt import assess

ROOT=Path(__file__).resolve().parent
FIXTURE_SHA="c7cca45b821fa832593aac85b0ca4dec3fa4343aa4a496398d59083bdddb57d9"


def trial():
    raw=(ROOT/"digits-topk-votes.json").read_bytes()
    if hashlib.sha256(raw).hexdigest()!=FIXTURE_SHA:
        raise ValueError("frozen score fixture hash mismatch")
    source=json.loads(raw)
    if source["schema"]!="ranklineage.digits-topk-votes.v1":
        raise ValueError("unknown vote fixture")
    labels=source["classes"];ids=source["sample_ids"];truth_labels=source["truth"]
    neighbors=source["neighbors"]
    if len(ids)!=540 or len(set(ids))!=540 or len(truth_labels)!=540:
        raise ValueError("unexpected sample roster")
    truth=dict(zip(ids,truth_labels));docs={}
    for n in neighbors:
        values=source["votes"][str(n)]
        if len(values)!=len(ids):raise ValueError("wrong vote row count")
        rows=[]
        for ident,row in zip(ids,values):
            if len(row)!=len(labels) or any(type(v) is not int or v<0 for v in row) or sum(row)!=n:
                raise ValueError("wrong integer vote row")
            rows.append({"id":ident,"probabilities":[str(Fraction(v,n)) for v in row]})
        docs[n]={"classes":labels,"rows":rows}
    results=[]
    for k in (1,2,3):
        for a,b in itertools.combinations(neighbors,2):
            r=assess(docs[a],docs[b],truth,k)
            r.update({"neighbors_a":a,"neighbors_b":b})
            results.append(r)
    recorded=json.loads((ROOT/"digits-paired-topk-observed.json").read_text())
    expected=[{k:v for k,v in r.items() if k!="native_extrema_verified"} for r in recorded["results"]]
    if results!=expected:
        raise RuntimeError("offline replay disagrees with recorded native witness grid")
    return {"fixture_sha256":FIXTURE_SHA,"rows":len(ids),"comparisons":len(results),
            "strict_reversals":sum(r["strict_ranking_reversal_possible"] for r in results),
            "false_reversals_separate_bounds":sum(r["separate_priority_loose_min"]<0<r["separate_priority_loose_max"]
                                                 and not r["strict_ranking_reversal_possible"] for r in results),
            "separate_bounds_wider":sum(r["separate_priority_loose_min"]<r["shared_min_b_minus_a"] or
                                       r["separate_priority_loose_max"]>r["shared_max_b_minus_a"] for r in results),
            "all_match_recorded_native_results":True,"model_fits_this_run":0,
            "native_metric_calls_this_run":0,"results":results}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--json",action="store_true",help="include all comparison rows")
    a=p.parse_args()
    result=trial()
    if not a.json:result.pop("results")
    print(json.dumps(result,sort_keys=True,indent=2))
