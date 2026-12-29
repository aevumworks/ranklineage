"""Exact-rational population moments of bounded, finite binary64 observations."""
from fractions import Fraction
import math

MAX_COUNT=4096

def reference(values):
    if (type(values) is not list or not 2<=len(values)<=MAX_COUNT
            or any(type(v) is not float or not math.isfinite(v) for v in values)):
        raise ValueError("2..4096 finite binary64 values required")
    exact=[Fraction.from_float(v) for v in values]
    n=len(exact);mean=sum(exact,Fraction())/n
    centered=[v-mean for v in exact]
    m2=sum((v*v for v in centered),Fraction())/n
    if not m2:raise ValueError("constant sample: standardized moments undefined")
    m3=sum((v**3 for v in centered),Fraction())/n
    m4=sum((v**4 for v in centered),Fraction())/n
    # Ratios are bounded; convert only after eliminating all huge/tiny powers.
    z=[math.copysign(math.sqrt(float(v*v/m2)), -1 if v<0 else 1) for v in centered]
    skew=math.copysign(math.sqrt(float(m3*m3/m2**3)), -1 if m3<0 else 1)
    kurtosis=float(m4/(m2*m2)-3)
    return {"zscore":z,"skew":skew,"kurtosis":kurtosis}

def classify(actual,expected,tolerance=1e-12):
    if type(tolerance) is not float or not math.isfinite(tolerance) or not 0<=tolerance<=0.001:
        raise ValueError("bounded explicit absolute tolerance required")
    aa=actual if type(actual) is list else [actual]
    ee=expected if type(expected) is list else [expected]
    if len(aa)!=len(ee) or any(type(v) is not float for v in aa):return "shape"
    if any(not math.isfinite(v) for v in aa):return "nonfinite"
    return "matched" if all(abs(a-e)<=tolerance for a,e in zip(aa,ee)) else "different"
