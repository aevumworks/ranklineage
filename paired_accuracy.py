"""Exact rank sensitivity to paired empirical resampling of binary correctness."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def assess(both_correct, a_only, b_only, both_wrong):
    counts=(both_correct,a_only,b_only,both_wrong)
    if any(type(k) is not int or k<0 for k in counts) or not 1<=sum(counts)<=1000:
        raise ValueError("need four nonnegative integer joint counts, total 1..1000")
    n=sum(counts)
    neutral=both_correct+both_wrong
    # Coefficients of (a_only*x + neutral + b_only/x)^n count
    # ordered resamples of the same n individually labelled test cases.
    dist=[1]
    for _ in range(n):
        nxt=[0]*(len(dist)+2)
        for i,c in enumerate(dist):
            if c:
                nxt[i]+=b_only*c
                nxt[i+1]+=neutral*c
                nxt[i+2]+=a_only*c
        dist=nxt
    total=n**n
    outcomes={"a_ahead":sum(dist[n+1:]),"tie":dist[n],"b_ahead":sum(dist[:n])}
    if sum(outcomes.values())!=total:
        raise AssertionError("resample count mismatch")
    return {"joint_counts":{"both_correct":both_correct,"a_only":a_only,"b_only":b_only,"both_wrong":both_wrong},
            "sample_count":n,"a_correct":both_correct+a_only,"b_correct":both_correct+b_only,
            "ordered_resamples":str(total),
            "outcome_counts":{k:str(v) for k,v in outcomes.items()},
            "empirical_percent":{k:round(float(Fraction(v,total)*100),6) for k,v in outcomes.items()}}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("joint_counts",type=Path)
    args=p.parse_args(argv)
    try:
        with args.joint_counts.open("rb") as f:
            raw=f.read(4097)
        if len(raw)>4096:raise ValueError("input exceeds 4096 bytes")
        data=json.loads(raw)
        if not isinstance(data,dict) or set(data)!={"both_correct","a_only","b_only","both_wrong"}:
            raise ValueError("expected four named joint counts")
        report=assess(**data)
    except (OSError,ValueError) as exc:
        p.exit(2,f"Cannot assess: {exc}\n")
    print(json.dumps(report,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
