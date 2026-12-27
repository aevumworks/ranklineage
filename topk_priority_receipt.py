"""Exact top-k sensitivity to one shared class tie-priority order."""
import argparse
from collections import Counter
import json
from pathlib import Path

from class_probability_receipt import table, read


def assess(probabilities, truth, k):
    classes, rows = table(probabilities)
    if not isinstance(truth,dict) or set(truth)!=set(rows) or any(not isinstance(t,str) or t not in classes for t in truth.values()):
        raise ValueError("truth roster must exactly match scored IDs and declared classes")
    n=len(classes)
    if type(k) is not int or not 1<=k<n or n>12:
        raise ValueError("exact shared-priority analysis requires 2..12 classes, 1 <= k < class count")
    index={c:i for i,c in enumerate(classes)}
    groups=[Counter() for _ in classes]
    guaranteed=possible=0
    for ident, scores in rows.items():
        c=truth[ident]
        val=scores[c]
        greater=sum(v>val for v in scores.values())
        tied=[index[label] for label,v in scores.items() if v==val]
        if greater>=k:
            continue
        possible+=1
        if greater+len(tied)<=k:
            guaranteed+=1
            continue
        mask=sum(1<<j for j in tied)
        groups[index[c]][(mask,k-greater)]+=1
    # Process priorities from highest to lowest. When class t is placed,
    # each ambiguous true-t row contributes exactly once according to the
    # number of earlier classes in its boundary tie. Suffix order cannot
    # change this contribution. DP gives tight integer min/max.
    size=1<<n
    lower=[None]*size;upper=[None]*size
    low_order=[None]*size;high_order=[None]*size
    lower[0]=upper[0]=0;low_order[0]=high_order[0]=()
    for mask in range(size):
        for t in range(n):
            bit=1<<t
            if mask&bit:continue
            step=sum(count for (tie,slots),count in groups[t].items() if (mask&tie).bit_count()<slots)
            nxt=mask|bit
            lo=lower[mask]+step;hi=upper[mask]+step
            if lower[nxt] is None or lo<lower[nxt]:
                lower[nxt]=lo;low_order[nxt]=low_order[mask]+(t,)
            if upper[nxt] is None or hi>upper[nxt]:
                upper[nxt]=hi;high_order[nxt]=high_order[mask]+(t,)
    def observed(priority):
        earlier=0;hits=guaranteed
        for t in priority:
            hits+=sum(count for (tie,slots),count in groups[t].items() if (earlier&tie).bit_count()<slots)
            earlier|=1<<t
        return hits
    minimum=guaranteed+lower[-1];maximum=guaranteed+upper[-1]
    if observed(low_order[-1])!=minimum or observed(high_order[-1])!=maximum:
        raise RuntimeError("priority witness inconsistency")
    return {"rows":len(rows),"k":k,"class_count":n,"certain_hits":guaranteed,
            "possible_hits_rowwise":possible,"ambiguous_truth_rows":possible-guaranteed,
            "shared_priority_min_hits":minimum,"shared_priority_max_hits":maximum,
            "min_priority_highest_first":[classes[i] for i in low_order[-1]],
            "max_priority_highest_first":[classes[i] for i in high_order[-1]],
            "declared_last_column_first_hits":observed(tuple(reversed(range(n)))),
            "declared_first_column_first_hits":observed(tuple(range(n)))}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("probabilities",type=Path)
    p.add_argument("truth",type=Path)
    p.add_argument("--k",type=int,required=True)
    a=p.parse_args()
    try:
        result=assess(read(a.probabilities),read(a.truth),a.k)
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"review unavailable: incompatible probability or truth roster\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":main()
