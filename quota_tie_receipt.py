"""Exact fixed-quota selective accuracy and confidence-boundary tie ambiguity."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from class_probability_receipt import read
from probability_brier_receipt import probability


def shared_extrema(data,ta,tb,take_a,take_b,base_a,base_b):
    """Exact gap extrema over every common total priority (bounded overlap).

    Two selected prefixes of the intersection must be nested. For each
    orientation, assign intersection cases to both, larger prefix only, or
    neither. A DP retains min/max contribution per pair of resulting counts.
    Outside the intersection, each model's tie selection is independent.
    """
    common=ta&tb
    if len(common)>128:
        raise ValueError("shared tie intersection exceeds 128-case exact budget")
    a_only=ta-common;b_only=tb-common
    good_a=sum(data[i][0][1] for i in a_only)
    good_b=sum(data[i][1][1] for i in b_only)
    def outside(count,n,good):
        if not 0<=count<=n:return None
        return max(0,count-(n-good)),min(count,good)
    low=None;high=None
    for a_shorter in (True,False):
        # States: selected in both, selected only by the longer prefix.
        # Ordering individual cases is immaterial once these counts are
        # chosen, but contributions depend on their paired correctness.
        dp={(0,0):(0,0)}
        for i in sorted(common):
            ac=int(data[i][0][1]);bc=int(data[i][1][1]);next_dp={}
            for (both,middle),(l,h) in dp.items():
                for key,delta in (((both,middle),0),((both+1,middle),ac-bc),
                                  ((both,middle+1),-bc if a_shorter else ac)):
                    lo,hi=l+delta,h+delta
                    if key in next_dp:
                        old=next_dp[key];next_dp[key]=(min(old[0],lo),max(old[1],hi))
                    else:next_dp[key]=(lo,hi)
            dp=next_dp
        for (both,middle),(l,h) in dp.items():
            xa,xb=(both,both+middle) if a_shorter else (both+middle,both)
            aa=outside(take_a-xa,len(a_only),good_a);bb=outside(take_b-xb,len(b_only),good_b)
            if aa is None or bb is None:continue
            candidate_low=base_a-base_b+l+aa[0]-bb[1]
            candidate_high=base_a-base_b+h+aa[1]-bb[0]
            low=candidate_low if low is None else min(low,candidate_low)
            high=candidate_high if high is None else max(high,candidate_high)
    if low is None or high is None:raise ValueError("no feasible common priority")
    return {"intersection_count":len(common),"gap_correct_bounds":[low,high],
            "strict_winner_for_every_common_priority":"a" if low>0 else "b" if high<0 else None,
            "opposite_strict_winners_attainable":low<0<high}


def compare(rows,quota,order=None,*,shared_exact=False):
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
        return result,selected,tied,take,base
    a,sa,ta,qa,ba=report(0);b,sb,tb,qb,bb=report(1)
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
    if shared_exact:
        result["exact_common_priority"]=shared_extrema(data,ta,tb,qa,qb,ba,bb)
        xl,xh=result["exact_common_priority"]["gap_correct_bounds"]
        assert lo<=xl<=xh<=hi
        if order is not None:assert xl<=gap<=xh
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paired_rows",type=Path);p.add_argument("--quota",required=True,type=int)
    p.add_argument("--tie-order",type=Path,help="explicit shared permutation of all paired IDs")
    p.add_argument("--shared-exact",action="store_true",help="exact extrema over common priority, at most 128 overlapping boundary cases")
    a=p.parse_args()
    try:r=compare(read(a.paired_rows),a.quota,None if a.tie_order is None else read(a.tie_order),shared_exact=a.shared_exact)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"quota tie review unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0
if __name__=="__main__":raise SystemExit(main())
