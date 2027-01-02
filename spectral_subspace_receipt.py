"""Exact rational top-subspace leakage bound for a separated spectral cut."""
import argparse
from fractions import Fraction
import hashlib
import json
from spectral_cut_receipt import rational,review as cut_review,load,unique


def checked(x):
    if x.numerator.bit_length()>8192 or x.denominator.bit_length()>8192:
        raise ValueError("subspace rational intermediate budget")
    return x


def dot(a,b):
    s=Fraction(0)
    for x,y in zip(a,b):
        if x and y:s=checked(s+x*y)
    return s


def review(plan,delivered):
    if type(plan)is not dict or set(plan)!={"matrix","cut","guard","k","max_gram_row_sum","max_leakage_sq"}:
        raise ValueError("explicit cut and certificate thresholds required")
    if type(delivered)is not dict or set(delivered)!={"values","vectors"}:
        raise ValueError("explicit eigenvalues and column vectors required")
    gram_limit=rational(plan["max_gram_row_sum"]);leak_limit=rational(plan["max_leakage_sq"])
    if not 0<=gram_limit<1 or not 0<=leak_limit<=1:
        raise ValueError("bounded exact thresholds")
    base={k:plan[k] for k in ("matrix","cut","guard","k")}
    rank=cut_review(base,delivered["values"])
    if not rank["match"]:
        return {"match":False,"status":"rank_cut_mismatch","cut":rank,
                "gram_row_sum":None,"leakage_sq_bound":None}
    n=len(base["matrix"]);k=rank["exact_above"]
    vectors=delivered["vectors"]
    if type(vectors)is not list or len(vectors)!=k or any(type(v)is not list or len(v)!=n for v in vectors):
        raise ValueError("ordered full-length column vectors required")
    v=[list(map(rational,col)) for col in vectors]
    rows=[]
    for i in range(k):
        total=Fraction(0)
        for j in range(k):
            total=checked(total+abs(dot(v[i],v[j])-int(i==j)))
        rows.append(total)
    eta=max(rows)
    if eta>gram_limit or eta>=1:
        return {"match":False,"status":"gram_mismatch","cut":rank,
                "gram_row_sum":str(eta),"leakage_sq_bound":None}
    # Outside the wanted eigenspace, every true eigenvalue is < cut-guard.
    # The exact squared residual divided by separation^2 bounds each
    # column's unwanted projection; Gram conditioning converts this to
    # a bound for the orthonormalized delivered span.
    matrix=[[ (j,rational(x)) for j,x in enumerate(row) if rational(x) ]
            for row in base["matrix"]]
    lower=rational(base["cut"])-rational(base["guard"])
    leakage=Fraction(0)
    for col,raw_value in zip(v,delivered["values"]):
        lam=rational(raw_value)
        residual=[]
        for i,row in enumerate(matrix):
            value=Fraction(0)
            for j,a in row:
                value=checked(value+a*col[j])
            residual.append(checked(value-lam*col[i]))
        sq=dot(residual,residual)
        separation=lam-lower
        leakage=checked(leakage+sq/(separation*separation))
    bound=checked(leakage/(1-eta))
    return {"match":bound<=leak_limit,"status":"matched" if bound<=leak_limit else "leakage_bound_exceeded",
            "cut":rank,"gram_row_sum":str(eta),"leakage_sq_bound":str(bound)}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved");p.add_argument("delivered");p.add_argument("--approved-sha256",required=True)
    a=p.parse_args()
    try:
        raw=load(a.approved)
        if hashlib.sha256(raw).hexdigest()!=a.approved_sha256:raise ValueError("approved pin")
        result=review(json.loads(raw,object_pairs_hook=unique),json.loads(load(a.delivered),object_pairs_hook=unique))
    except (ValueError,TypeError,OverflowError,OSError,RecursionError):
        p.exit(2,"spectral subspace evidence unavailable\n")
    print(json.dumps(result,sort_keys=True));return int(not result["match"])

if __name__=="__main__":raise SystemExit(main())
