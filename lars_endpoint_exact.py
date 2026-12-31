"""Independent small-design exact-rational OLS endpoint oracle.

Input values are interpreted as their exact finite binary64 rationals.
No floating-point linear-algebra or producer is needed for this oracle.
"""
from fractions import Fraction
import math

MAX_ROWS=64
MAX_COLUMNS=10


def _number(x):
    if type(x) not in (float,int) or abs(x)>1e12 or not math.isfinite(x):
        raise ValueError("finite bounded numeric values required")
    return Fraction(float(x))


def _sum_sq(xs):
    return sum((v*v for v in xs),Fraction(0))


def solve(design,target):
    if not isinstance(design,(list,tuple)) or not 1<=len(design)<=MAX_ROWS or len(target)!=len(design):
        raise ValueError("unsupported design dimensions")
    p=len(design[0])
    if not 1<=p<=MAX_COLUMNS or len(design)<p or any(len(row)!=p for row in design):
        raise ValueError("unsupported design dimensions")
    A=[[_number(x) for x in row] for row in design]
    y=[_number(x) for x in target]
    cols=list(zip(*A))
    def dot(a,b):
        return sum((x*z for x,z in zip(a,b)),Fraction(0))
    gram=[[dot(a,b) for b in cols]+[dot(a,y)] for a in cols]
    # Exact Gauss-Jordan on normal equations; pivots are exact rationals.
    for k in range(p):
        pivot=next((i for i in range(k,p) if gram[i][k]),None)
        if pivot is None:
            raise ValueError("full column rank required")
        gram[k],gram[pivot]=gram[pivot],gram[k]
        v=gram[k][k]
        gram[k]=[x/v for x in gram[k]]
        for i in range(p):
            if i==k:continue
            v=gram[i][k]
            if v:gram[i]=[x-v*z for x,z in zip(gram[i],gram[k])]
    beta=[row[-1] for row in gram]
    reference=[dot(row,beta) for row in A]
    # An exact orthogonality invariant checks the integer/rational solver.
    if any(dot(col,[t-r for t,r in zip(y,reference)]) for col in cols):
        raise ArithmeticError("exact endpoint residual invariant")
    return A,y,reference


def check(solved,predictions,tolerance=1e-8):
    A,y,ref=solved
    if len(predictions)!=len(ref) or not 1e-12<=tolerance<=1e-4:
        raise ValueError("invalid prediction count or tolerance")
    pred=[_number(v) for v in predictions]
    err=_sum_sq(a-b for a,b in zip(pred,ref))
    refnorm=max(Fraction(1),_sum_sq(ref))
    residual=[a-b for a,b in zip(y,pred)]
    normal=_sum_sq(sum((x*z for x,z in zip(col,residual)),Fraction(0))
                   for col in zip(*A))
    normal_scale=max(Fraction(1),_sum_sq(v for row in A for v in row)*_sum_sq(y))
    tol2=_number(tolerance)**2
    return {"prediction_accepted":err<=tol2*refnorm,"normal_equation_accepted":normal<=tol2*normal_scale,
            "accepted":err<=tol2*refnorm and normal<=tol2*normal_scale}
