"""Exact paired leave-one/two-out sensitivity of fixed versus observed macro-F1."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement
import json
from math import comb,prod
from pathlib import Path

from class_probability_receipt import read
from macro_roster_receipt import compare


def winner(a,b):
    return "a" if a>b else "b" if b>a else "tie"


def scores(groups, labels):
    truth=Counter();pred=[Counter(),Counter()];hits=[Counter(),Counter()]
    for (t,a,b),n in groups.items():
        if n<=0:continue
        truth[t]+=n
        for i,v in enumerate((a,b)):
            pred[i][v]+=n
            if v==t:hits[i][v]+=n
    if not truth:raise ValueError("empty retained cohort")
    fixed=[];observed=[]
    for i in range(2):
        def score(roster):
            terms=[Fraction(2*hits[i][k],truth[k]+pred[i][k]) if truth[k]+pred[i][k]
                   else Fraction(0) for k in roster]
            return sum(terms,Fraction())/len(terms)
        fixed.append(score(labels))
        observed.append(score(truth.keys()|pred[i].keys()))
    return fixed,observed


def outcomes(groups, labels):
    fixed,observed=scores(groups,labels)
    return winner(*fixed),winner(*observed)


def assess(rows,labels,first,second):
    baseline=compare(rows,labels)
    if first==second or first not in baseline["models"] or second not in baseline["models"]:
        raise ValueError("two distinct paired models required")
    groups=Counter((r["truth"],r["predictions"][first],r["predictions"][second])
                   for r in rows if r["truth"] in labels)
    n=sum(groups.values())
    if n<3 or len(groups)>100:
        raise ValueError("requires at least 3 rows and at most 100 joint outcome groups")
    base=outcomes(groups,labels)
    cases=[]
    for k in (1,2):
        counts=Counter()
        patterns=0
        for removed in combinations_with_replacement(sorted(groups),k):
            request=Counter(removed)
            if any(v>groups[g] for g,v in request.items()):continue
            ways=prod(comb(groups[g],v) for g,v in request.items())
            counts[outcomes(groups-request,labels)]+=ways
            patterns+=1
        if sum(counts.values())!=comb(n,k):
            raise AssertionError("paired omission multiplicity disagreement")
        cases.append({"omitted_rows":k,"distinct_outcome_patterns":patterns,
                      "paired_row_subsets":comb(n,k),
                      "winner_pairs":[{"fixed":a,"observed":b,"count":v}
                                      for (a,b),v in sorted(counts.items())],
                      "baseline_pair_retained":counts[base],
                      "strict_policy_reversals":counts["a","b"]+counts["b","a"]})
    return {"scope":"exact_paired_row_omission_macro_f1_zero_division_0",
            "models":{"a":first,"b":second},"selected_labels":labels,
            "cohort_rows":n,"joint_outcome_groups":len(groups),
            "baseline":{"fixed":base[0],"observed":base[1]},"cases":cases}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rows",type=Path);parser.add_argument("--label",action="append",required=True)
    parser.add_argument("--model-a",required=True);parser.add_argument("--model-b",required=True)
    args=parser.parse_args()
    try:r=assess(read(args.rows),args.label,args.model_a,args.model_b)
    except (OSError,ValueError,TypeError,RecursionError):
        parser.exit(2,"paired omission evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))


if __name__=="__main__":main()
