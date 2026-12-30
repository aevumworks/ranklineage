"""Exact conditional two-sided U tail for equally sized binary samples."""
from math import comb
from fractions import Fraction

def exact(n, x_ones, y_ones):
    if type(n) is not int or not 1<=n<=1024 or any(type(x) is not int or not 0<=x<=n for x in (x_ones,y_ones)):
        raise ValueError("bounded equal-sized binary samples required")
    m=x_ones+y_ones
    distance=abs(2*x_ones-m)
    lo,hi=max(0,m-n),min(n,m)
    denominator=comb(2*n,n)
    tail=0;total=0
    for k in range(lo,hi+1):
        weight=comb(m,k)*comb(2*n-m,n-k)
        total+=weight
        if abs(2*k-m)>=distance:tail+=weight
    if total!=denominator:raise ValueError("conditional allocation count mismatch")
    return {"twice_u":n*n+n*(2*x_ones-m),"assignments":denominator,
            "tail_assignments":tail,"p":str(Fraction(tail,denominator))}
