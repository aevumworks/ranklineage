"""Independent Mann–Whitney two-sided asymptotic reference for bounded integer samples."""
from collections import Counter
from fractions import Fraction
from math import erfc, sqrt

MAX_COUNT=200_000
MAX_ABS=2**24

def reference(x,y):
    """Exact doubled U and tie-adjusted variance; null p for zero variance.

    Inputs are integer observations exactly representable in float32. Only
    the two-sided asymptotic normal approximation with continuity correction.
    No inference about whether sampling assumptions hold.
    """
    if not 1<=len(x)<=MAX_COUNT or not 1<=len(y)<=MAX_COUNT:
        raise ValueError("sample count")
    if any(type(v) is not int or abs(v)>MAX_ABS for group in (x,y) for v in group):
        raise ValueError("bounded exact integer observations")
    a,b=Counter(x),Counter(y)
    lower=twice_u=ties=0
    for v in sorted(a.keys()|b.keys()):
        ac,bc=a[v],b[v]
        twice_u+=ac*(2*lower+bc)
        lower+=bc
        t=ac+bc
        ties+=t**3-t
    n,m=len(x),len(y);total=n+m
    variance=Fraction(n*m,12)*(total+1-Fraction(ties,total*(total-1)))
    if not variance:
        p=None
    else:
        # Umax = nm/2 + abs(Ux - nm/2); clip negative corrected z.
        delta=max(0,abs(twice_u-n*m)-1)/2
        p=erfc(delta/sqrt(float(variance))/sqrt(2))
    return {"twice_u":twice_u,"variance_numerator":variance.numerator,
            "variance_denominator":variance.denominator,"pvalue":p}
