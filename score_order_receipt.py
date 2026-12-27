"""Exact cross-label score-order comparison for two aligned binary score exports."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction
import io
import json
from pathlib import Path
import re

MAX_PAIRS=2_000_000
NUMBER=re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,4})?\Z")


def score(value):
    if not isinstance(value,str) or len(value)>100 or not NUMBER.fullmatch(value):
        raise ValueError("invalid score token")
    v=Decimal(value)
    if not v.is_finite() or not 0<=v<=1:
        raise ValueError("expected probability score")
    return v


def compare(reference,candidate):
    if not isinstance(reference,dict) or not isinstance(candidate,dict) or reference.keys()!=candidate.keys():
        raise ValueError("different or unsupported sample roster")
    if not 1<=len(reference)<=5000:raise ValueError("roster budget")
    positives=[];negatives=[]
    for k,(label,a) in reference.items():
        other,b=candidate[k]
        if label!=other or type(label)is not int or label not in (0,1):
            raise ValueError("truth mismatch")
        if not all(isinstance(v,Decimal) and v.is_finite() and 0<=v<=1 for v in (a,b)):
            raise ValueError("unsupported scores")
        (positives if label else negatives).append((a,b))
    n=len(positives)*len(negatives)
    if not 1<=n<=MAX_PAIRS:raise ValueError("cross-label pair budget")
    # Loss/tie/win: only compare positive to negative, not within-class ranks.
    matrix=[[0,0,0] for _ in range(3)]
    for ap,bp in positives:
        for an,bn in negatives:
            x=int(ap>an)-int(ap<an)+1
            y=int(bp>bn)-int(bp<bn)+1
            matrix[x][y]+=1
    before=sum(matrix[1])+2*sum(matrix[2])
    after=sum(row[1]+2*row[2] for row in matrix)
    return {"pairs":n,"positives":len(positives),"negatives":len(negatives),
            "transitions_loss_tie_win":matrix,"new_ties":matrix[0][1]+matrix[2][1],
            "broken_ties":matrix[1][0]+matrix[1][2],"strict_reversals":matrix[0][2]+matrix[2][0],
            "changed_pairs":n-sum(matrix[i][i] for i in range(3)),
            "reference_auc":str(Fraction(before,2*n)),"candidate_auc":str(Fraction(after,2*n)),
            "auc_delta":str(Fraction(after-before,2*n))}


def load(path):
    with path.open("rb") as stream:raw=stream.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError("byte budget")
    reader=csv.reader(io.StringIO(raw.decode("utf-8"),newline=""),strict=True)
    if next(reader,None)!=["id","label","score"]:raise ValueError("expected exact header")
    result={}
    for row in reader:
        if len(row)!=3 or not row[0] or len(row[0])>200 or row[0] in result or row[1] not in ("0","1"):
            raise ValueError("invalid or duplicate sample")
        result[row[0]]=(int(row[1]),score(row[2]))
        if len(result)>5000:raise ValueError("row budget")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference",type=Path);p.add_argument("candidate",type=Path)
    a=p.parse_args()
    try:r=compare(load(a.reference),load(a.candidate))
    except (OSError,ValueError,UnicodeError,csv.Error,InvalidOperation):
        p.exit(2,"score order evidence unavailable\n")
    print(json.dumps(r,indent=2))
    raise SystemExit(int(r["changed_pairs"]!=0))
