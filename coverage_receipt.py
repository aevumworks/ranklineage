"""Audit paired selective-accuracy reports without splitting confidence ties."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

from class_probability_receipt import read
from probability_brier_receipt import probability


def curve(rows):
    groups=defaultdict(lambda:[0,0])
    for score,correct in rows:
        groups[score][0]+=1
        groups[score][1]+=correct
    n=c=0;points=[]
    for t,(size,good) in sorted(groups.items(),reverse=True):
        n+=size;c+=good
        points.append((t,n,c))
    return points


def metric(point,total):
    t,n,c=point
    return {"threshold":str(t),"accepted":n,"correct":c,"coverage":str(Fraction(n,total)),
            "conditional_accuracy":str(Fraction(c,n)) if n else None,
            "correct_per_all_rows":str(Fraction(c,total))}


def compare(rows,threshold,min_coverage):
    t,minimum=probability(threshold),probability(min_coverage)
    if minimum==0 or not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError("positive coverage and 1..10000 paired rows required")
    seen=set();a=[];b=[]
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"id","a_confidence","a_correct","b_confidence","b_correct"}
            or not isinstance(row["id"],str) or not 1<=len(row["id"])<=256 or row["id"] in seen
            or type(row["a_correct"]) is not bool or type(row["b_correct"]) is not bool):
            raise ValueError("unique ID and paired confidence/correctness required")
        seen.add(row["id"])
        a.append((probability(row["a_confidence"]),row["a_correct"]))
        b.append((probability(row["b_confidence"]),row["b_correct"]))
    n=len(rows); ca,cb=curve(a),curve(b)
    def at_threshold(points):
        return metric(next(((t,k,c) for q,k,c in reversed(points) if q>=t),(t,0,0)),n)
    def at_minimum(points):
        return metric(next(p for p in points if p[1]>=minimum*n),n)
    def higher(x,y):
        if x["conditional_accuracy"] is None or y["conditional_accuracy"] is None:return None
        p,q=Fraction(x["conditional_accuracy"]),Fraction(y["conditional_accuracy"])
        return "a" if p>q else "b" if q>p else "tie"
    def pair(x,y):
        return {"a":x,"b":y,"equal_coverage":x["accepted"]==y["accepted"],
                "higher_conditional_accuracy":higher(x,y)}
    return {"scope":"paired_predictions_whole_confidence_groups","rows":n,
            "all_rows":pair(metric(ca[-1],n),metric(cb[-1],n)),
            "fixed_confidence_threshold":pair(at_threshold(ca),at_threshold(cb)),
            "minimum_coverage":str(minimum),
            "at_minimum_coverage":pair(at_minimum(ca),at_minimum(cb)),
            "joint_positive_accepted_counts":sorted({p[1] for p in ca}&{p[1] for p in cb})}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("paired_rows",type=Path)
    p.add_argument("--threshold",required=True);p.add_argument("--min-coverage",required=True)
    a=p.parse_args()
    try:r=compare(read(a.paired_rows),a.threshold,a.min_coverage)
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"coverage review unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
