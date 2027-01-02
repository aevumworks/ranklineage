"""Exact integer midrank receipt for finite Spearman coefficient only."""
import argparse
from decimal import Decimal,localcontext
import json
from pathlib import Path
import sys

LIMIT=4*1024*1024

def check_number(x):
    if type(x) is int:
        if abs(x)>10**30:raise ValueError("integer magnitude")
    elif type(x) is Decimal:
        if not x.is_finite() or len(x.as_tuple().digits)>40 or abs(x.as_tuple().exponent)>30 or abs(x)>10**30:
            raise ValueError("decimal budget")
    else:raise ValueError("finite numeric tokens required")
    return x

def midrank2(xs):
    n=len(xs)
    indices=sorted(range(n),key=xs.__getitem__)
    ranks=[0]*n
    i=0
    while i<n:
        j=i+1
        while j<n and xs[indices[j]]==xs[indices[i]]:j+=1
        for k in range(i,j):ranks[indices[k]]=i+j+1
        i=j
    return ranks

def terms(x,y):
    if type(x) is not list or type(y) is not list or len(x)!=len(y) or not 2<=len(x)<=100000:
        raise ValueError("two aligned finite vectors")
    a=midrank2([check_number(v) for v in x]);b=midrank2([check_number(v) for v in y])
    mean=len(a)+1
    a=[v-mean for v in a];b=[v-mean for v in b]
    return sum(i*j for i,j in zip(a,b)),sum(i*i for i in a),sum(j*j for j in b)

def coefficient(parts):
    cross,xx,yy=parts
    if not xx or not yy:return None
    with localcontext() as ctx:
        ctx.prec=50
        return Decimal(cross)/(Decimal(xx*yy).sqrt())

def check(x,y,observed):
    parts=terms(x,y);want=coefficient(parts)
    if observed is not None:observed=Decimal(check_number(observed))
    if want is None or observed is None:ok=want is None and observed is None
    else:ok=abs(want-observed)<=Decimal("1e-12")
    return dict(accepted=ok,cross=parts[0],x_square=parts[1],y_square=parts[2],
                expected=None if want is None else str(want),
                observed=None if observed is None else str(observed))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("contract",type=Path,help="JSON x, y, observed (null for undefined)")
    a=p.parse_args()
    try:
        if a.contract.stat().st_size>LIMIT:raise ValueError("file budget")
        def pairs(items):
            out={}
            for k,v in items:
                if k in out:raise ValueError("duplicate key")
                out[k]=v
            return out
        d=json.loads(a.contract.read_bytes(),parse_float=Decimal,object_pairs_hook=pairs)
        if type(d) is not dict or set(d)!={"x","y","observed"}:raise ValueError("contract shape")
        r=check(d["x"],d["y"],d["observed"]);print(json.dumps(r))
        return 0 if r["accepted"] else 1
    except (ValueError,TypeError,OSError,ArithmeticError) as e:
        print(json.dumps({"accepted":False,"error":str(e)}));return 2
if __name__=="__main__":sys.exit(main())
