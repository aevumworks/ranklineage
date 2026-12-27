"""Exact fixed-quota selective accuracy and confidence-boundary tie ambiguity."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from class_probability_receipt import read
from probability_brier_receipt import probability


def compare(rows,quota,order=None):
    if not isinstance(rows,list) or not 1<=len(rows)<=10000 or type(quota) is not int or not 1<=quota<=len(rows):
        raise ValueError("bounded paired roster and positive quota required")
    data={}
    for r in rows:
        if (not isinstance(r,dict) or set(r)!={"id","a_confidence","a_correct","b_confidence","b_correct"}
            or not isinstance(r["id"],str) or not 1<=len(r["id"])<=256 or r["id"] in data
            or type(r["a_correct"]) is not bool or type(r["b_correct"]) is not bool):
            raise ValueError("unique paired IDs and boolean correctness required")
        data[r["id"]]=[(probability(r[key+"_confidence"]),r[key+"_correct"]) for key in ("a","b")]
    if order is not None and (not isinstance(order,list) or len(order)!=len(data)
            or any(not isinstance(i,str) for i in order) or len(set(order))!=len(data) or set(order)!=set(data)):
        raise ValueError("priority must be a complete permutation of paired IDs")
    def report(k):
        scores={i:row[k][0] for i,row in data.items()}
        boundary=sorted(scores.values(),reverse=True)[quota-1]
        fixed=[i for i,s in scores.items() if s>boundary]
        tied={i for i,s in scores.items() if s==boundary}
        take=quota-len(fixed);base=sum(data[i][k][1] for i in fixed)
        good=sum(data[i][k][1] for i in tied);bad=len(tied)-good
        low=base+max(0,take-bad);high=base+min(take,good)
        result={"boundary":str(boundary),"strictly_above":len(fixed),"boundary_count":len(tied),
                "boundary_selected":take,"min_correct":low,"max_correct":high,
                "min_accuracy":str(Fraction(low,quota)),"max_accuracy":str(Fraction(high,quota))}
        selected=None
        if order is not None:
            selected=set(fixed)|set([i for i in order if i in tied][:take])
            correct=sum(data[i][k][1] for i in selected)
            result["chosen_correct"]=correct;result["chosen_accuracy"]=str(Fraction(correct,quota))
        return result,selected
    a,sa=report(0);b,sb=report(1)
    # Individually sharp bounds; not a claim that both extremes can be
    # achieved under the same priority permutation.
    lo=a["min_correct"]-b["max_correct"];hi=a["max_correct"]-b["min_correct"]
    result={"scope":"fixed_quota_individual_boundary_extrema_and_optional_shared_priority",
            "rows":len(data),"quota":quota,"coverage":str(Fraction(quota,len(data))),
            "a":a,"b":b,"independent_gap_correct_bounds":[lo,hi],
            "strict_winner_for_all_independent_ties":"a" if lo>0 else "b" if hi<0 else None,
            "joint_extrema_asserted":False,"shared_priority":None}
    if order is not None:
        gap=a["chosen_correct"]-b["chosen_correct"]
        result["shared_priority"]={"order_sha256":hashlib.sha256(json.dumps(order,ensure_ascii=False,separators=(",",":")).encode()).hexdigest(),
            "common_selected":len(sa&sb),"a_minus_b_correct":gap,"winner":"a" if gap>0 else "b" if gap<0 else "tie"}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paired_rows",type=Path);p.add_argument("--quota",required=True,type=int)
    p.add_argument("--tie-order",type=Path,help="explicit shared permutation of all paired IDs")
    a=p.parse_args()
    try:r=compare(read(a.paired_rows),a.quota,None if a.tie_order is None else read(a.tie_order))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"quota tie review unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
