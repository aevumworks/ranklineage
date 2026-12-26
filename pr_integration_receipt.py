"""Compare grouped average precision and trapezoidal PR area on one exact roster."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def metrics(truth,score):
    if (len(truth)!=len(score) or not 2<=len(truth)<=2048
            or any(type(v) is not bool for v in truth)
            or any(type(v) is not int or abs(v)>10**9 for v in score)):
        raise ValueError("expected bounded binary truth and integer priority arrays")
    positives=sum(truth)
    if positives in (0,len(truth)):
        raise ValueError("both truth classes required")
    blocks={}
    for t,s in zip(truth,score):
        n,p=blocks.get(s,(0,0));blocks[s]=(n+1,p+int(t))
    if len(blocks)>512:
        raise ValueError("threshold group budget exceeded")
    count=hit=0
    prev_r=Fraction(0);prev_p=Fraction(1)
    ap=trap=Fraction(0)
    for s in sorted(blocks,reverse=True):
        n,p=blocks[s];count+=n;hit+=p
        r=Fraction(hit,positives);prec=Fraction(hit,count)
        delta=r-prev_r
        ap+=delta*prec
        trap+=delta*(prev_p+prec)/2
        prev_r,prev_p=r,prec
    return ap,trap


def order(a,b):
    return "a" if a>b else "b" if a<b else "tie"


def assess(rows):
    if not isinstance(rows,list) or not 2<=len(rows)<=2048:
        raise ValueError("expected bounded nonempty roster")
    seen=set();truth=[];a=[];b=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","truth","a","b"}:
            raise ValueError("expected id, truth and two integer scores")
        ident=row["id"]
        if not isinstance(ident,str) or not ident or len(ident)>256 or ident in seen:
            raise ValueError("distinct bounded string row ids required")
        seen.add(ident)
        truth.append(row["truth"]);a.append(row["a"]);b.append(row["b"])
    x,y=metrics(truth,a),metrics(truth,b)
    ap,trap=order(x[0],y[0]),order(x[1],y[1])
    return {"rows":len(rows),"positives":sum(truth),
            "a_ap":str(x[0]),"b_ap":str(y[0]),"a_trapezoid":str(x[1]),"b_trapezoid":str(y[1]),
            "ap_order":ap,"trapezoid_order":trap,
            "strict_reversal":{ap,trap}=={"a","b"}}


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError("duplicate JSON member")
        result[k]=v
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows",type=Path)
    a=p.parse_args()
    try:
        with a.rows.open("rb") as f:
            raw=f.read(1024*1024+1)
        if len(raw)>1024*1024:raise ValueError("input exceeds 1 MiB")
        result=assess(json.loads(raw,object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,RecursionError):
        p.exit(2,"PR integration review unavailable\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":main()
