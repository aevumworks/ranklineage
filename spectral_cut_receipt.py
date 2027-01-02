"""Exact rational inertia count for a bounded symmetric spectral cut."""
from fractions import Fraction
import argparse,hashlib,json,re
from pathlib import Path

R=re.compile(r"[+-]?[0-9]{1,64}(?:/[1-9][0-9]{0,63}|\.[0-9]{1,64})?")


def rational(value):
    if type(value)is int and value.bit_length()<=256:return Fraction(value)
    if type(value)is str and R.fullmatch(value):return Fraction(value)
    raise ValueError("bounded exact rational required")


def inertia(matrix,cut):
    """Count eigenvalues below/equal/above cut by exact congruence."""
    n=len(matrix) if type(matrix)is list else 0
    if not 1<=n<=128 or any(type(r)is not list or len(r)!=n for r in matrix):
        raise ValueError("bounded symmetric square matrix")
    a=[[rational(v) for v in row] for row in matrix];c=rational(cut)
    for i in range(n):
        for j in range(i):
            if a[i][j]!=a[j][i]:raise ValueError("exact symmetry required")
        a[i][i]-=c
    if all(not a[i][j] for i in range(n) for j in range(i)):
        diag=[a[i][i] for i in range(n)]
        return {"above":sum(d>0 for d in diag),"below":sum(d<0 for d in diag),"equal":sum(d==0 for d in diag)}
    positive=negative=zero=0
    def perm(indices):
        nonlocal a
        a=[[a[i][j] for j in indices] for i in indices]
    while a:
        n=len(a);d=next((i for i in range(n) if a[i][i]),None)
        if d is not None:
            perm([d]+[i for i in range(n) if i!=d]);v=a[0][0]
            positive+=v>0;negative+=v<0
            r=a[0][1:]
            a=[[a[i+1][j+1]-r[i]*r[j]/v for j in range(n-1)] for i in range(n-1)]
        else:
            pair=next(((i,j) for i in range(n) for j in range(i+1,n) if a[i][j]),None)
            if pair is None:
                zero+=n;break
            i,j=pair;perm([i,j]+[k for k in range(n) if k not in (i,j)])
            v=a[0][1];u=a[0][2:];w=a[1][2:];positive+=1;negative+=1
            a=[[a[i+2][j+2]-(u[i]*w[j]+w[i]*u[j])/v for j in range(n-2)] for i in range(n-2)]
        if any(x.numerator.bit_length()>4096 or x.denominator.bit_length()>4096 for row in a for x in row):
            raise ValueError("exact elimination intermediate budget")
    return {"above":positive,"below":negative,"equal":zero}


def review(plan,returned):
    if type(plan)is not dict or set(plan)!={"matrix","cut","guard","k"}:
        raise ValueError("explicit matrix, cut, guard and rank count")
    k=plan["k"];c=rational(plan["cut"]);g=rational(plan["guard"])
    if type(k)is not int or k<1 or g<=0:raise ValueError("positive rank and guard")
    lo=inertia(plan["matrix"],str(c-g));hi=inertia(plan["matrix"],str(c+g))
    if lo["equal"] or hi["equal"] or lo["above"]!=hi["above"] or hi["above"]!=k:
        raise ValueError("cut not certified to separate exactly k above guard")
    if type(returned)is not list or len(returned)>128:raise ValueError("bounded returned eigenvalue roster")
    values=list(map(rational,returned))
    above=sum(v>c+g for v in values)
    return {"match":len(values)==k and above==k,"exact_above":k,"returned":len(values),
            "returned_above_guard":above}


def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("duplicate key")
        d[k]=v
    return d


def load(path):
    with Path(path).open("rb") as f:raw=f.read(2*1024*1024+1)
    if len(raw)>2*1024*1024:raise ValueError("JSON budget")
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved");p.add_argument("returned");p.add_argument("--approved-sha256",required=True);a=p.parse_args()
    try:
        raw=load(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.approved_sha256:raise ValueError("approved pin")
        result=review(json.loads(raw,object_pairs_hook=unique),json.loads(load(a.returned),object_pairs_hook=unique))
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):
        p.exit(2,"spectral cut evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["match"])

if __name__=="__main__":raise SystemExit(main())
