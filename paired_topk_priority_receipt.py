"""Bound B-minus-A top-k hits under one class tie priority shared by both."""
import argparse
from collections import Counter
import json
from pathlib import Path

from class_probability_receipt import table, read


def coefficient(rows, truth, labels, k):
    index={c:i for i,c in enumerate(labels)}
    base=0;groups=[Counter() for _ in labels]
    for ident,values in rows.items():
        label=truth[ident]
        val=values[label]
        greater=sum(v>val for v in values.values())
        tied=[index[c] for c,v in values.items() if v==val]
        if greater>=k:continue
        if greater+len(tied)<=k:base+=1;continue
        groups[index[label]][(sum(1<<i for i in tied),k-greater)]+=1
    return base,groups


def extrema(groups, base):
    n=len(groups);size=1<<n
    lo=[None]*size;hi=[None]*size;low=[None]*size;high=[None]*size
    lo[0]=hi[0]=base;low[0]=high[0]=()
    for mask in range(size):
        for t in range(n):
            bit=1<<t
            if mask&bit:continue
            gain=sum(w for (tied,slots),w in groups[t].items() if (mask&tied).bit_count()<slots)
            dest=mask|bit
            p=lo[mask]+gain;q=hi[mask]+gain
            if lo[dest] is None or p<lo[dest]:
                lo[dest]=p;low[dest]=low[mask]+(t,)
            if hi[dest] is None or q>hi[dest]:
                hi[dest]=q;high[dest]=high[mask]+(t,)
    return lo[-1],hi[-1],low[-1],high[-1]


def evaluate(groups, base, priority):
    earlier=0;count=base
    for t in priority:
        count+=sum(w for (tied,slots),w in groups[t].items() if (earlier&tied).bit_count()<slots)
        earlier|=1<<t
    return count


def assess(a,b,truth,k):
    ca,ra=table(a);cb,rb=table(b)
    if (set(ca)!=set(cb) or set(ra)!=set(rb) or not isinstance(truth,dict) or
        set(truth)!=set(ra) or any(not isinstance(t,str) or t not in ca for t in truth.values())):
        raise ValueError("identical explicit class/sample/truth roster required")
    n=len(ca)
    if n>12 or type(k) is not int or not 1<=k<n:
        raise ValueError("exact shared priority requires 2..12 classes and valid k")
    abase,ag=coefficient(ra,truth,ca,k);bbase,bg=coefficient(rb,truth,ca,k)
    signed=[Counter(g) for g in bg]
    for i in range(n):signed[i].subtract(ag[i])
    lo,hi,low,high=extrema(signed,bbase-abase)
    amin,amax,*_=extrema(ag,abase)
    bmin,bmax,*_=extrema(bg,bbase)
    def witness(order):
        ah=evaluate(ag,abase,order);bh=evaluate(bg,bbase,order)
        return {"priority_highest_first":[ca[t] for t in order],"a_hits":ah,"b_hits":bh,"b_minus_a":bh-ah}
    minimal=witness(low);maximal=witness(high)
    if minimal["b_minus_a"]!=lo or maximal["b_minus_a"]!=hi:
        raise RuntimeError("priority witness mismatch")
    return {"rows":len(ra),"k":k,"class_count":n,
            "shared_min_b_minus_a":lo,"shared_max_b_minus_a":hi,
            "separate_priority_loose_min":bmin-amax,"separate_priority_loose_max":bmax-amin,
            "strict_ranking_reversal_possible":lo<0<hi,
            "min_witness":minimal,"max_witness":maximal}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("a",type=Path);p.add_argument("b",type=Path);p.add_argument("truth",type=Path)
    p.add_argument("--k",type=int,required=True);args=p.parse_args()
    try:
        report=assess(read(args.a),read(args.b),read(args.truth),args.k)
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"unavailable: invalid class, score, truth or sample roster\n")
    print(json.dumps(report,sort_keys=True))


if __name__=="__main__":main()
