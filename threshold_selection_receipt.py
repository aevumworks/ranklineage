"""Choose binary F1 threshold on declared calibration IDs, score disjoint test IDs."""
import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path

from class_probability_receipt import read
from probability_brier_receipt import probability


def roster(rows):
    if not isinstance(rows,list) or not 2<=len(rows)<=10000:
        raise ValueError("expected bounded binary forecast rows")
    result={}
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={"id","truth","score"}
                or not isinstance(row["id"],str) or not 1<=len(row["id"])<=256
                or row["id"] in result or type(row["truth"]) is not bool):
            raise ValueError("unique literal IDs, boolean truth and exact scores required")
        result[row["id"]]=(row["truth"],probability(row["score"]))
    if len({truth for truth,_ in result.values()})!=2:
        raise ValueError("both truth classes required")
    return result


def f1(tp,fp,fn):
    return Fraction(2*tp,2*tp+fp+fn) if 2*tp+fp+fn else Fraction(0)


def choose(rows):
    groups=defaultdict(lambda:[0,0])
    positives=sum(y for y,_ in rows.values())
    for truth,score in rows.values():groups[score][int(not truth)]+=1
    # Score >= threshold, exact grouped ties, largest threshold on equal F1.
    # Candidate 1 is included even with no observations at 1.
    groups[Fraction(1)]
    tp=fp=0; best=None
    for t,(a,b) in sorted(groups.items(),reverse=True):
        tp+=a;fp+=b
        metric=f1(tp,fp,positives-tp)
        if best is None or metric>best[1]:best=(t,metric)
    return best


def evaluate(rows,t):
    tp=sum(y and q>=t for y,q in rows.values())
    fp=sum(not y and q>=t for y,q in rows.values())
    fn=sum(y and q<t for y,q in rows.values())
    return {"tp":tp,"fp":fp,"fn":fn,"f1":str(f1(tp,fp,fn))}


def assess(calibration,test,*,diagnostic=False):
    a,b=roster(calibration),roster(test)
    if a.keys()&b.keys():raise ValueError("calibration and test IDs must be disjoint")
    threshold,score=choose(a)
    report={"calibration_rows":len(a),"test_rows":len(b),
            "calibration_selected_threshold":str(threshold),"calibration_f1":str(score),
            "heldout":evaluate(b,threshold)}
    if diagnostic:
        t,_=choose(b)
        report["test_optimized_diagnostic"]={"threshold":str(t),**evaluate(b,t)}
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("calibration",type=Path);p.add_argument("test",type=Path)
    p.add_argument("--diagnostic-test-optimization",action="store_true")
    a=p.parse_args()
    try:r=assess(read(a.calibration),read(a.test),diagnostic=a.diagnostic_test_optimization)
    except (OSError,ValueError,KeyError,TypeError,RecursionError):
        p.exit(2,"threshold review unavailable\n")
    print(json.dumps(r,sort_keys=True));return 0


if __name__=="__main__":raise SystemExit(main())
