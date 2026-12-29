"""Exact integer population excess kurtosis from independently pinned source segments."""
import argparse
from decimal import Decimal,InvalidOperation
from fractions import Fraction
import hashlib
import json
from math import comb
from pathlib import Path
import re

MAX_BYTES=4*1024*1024
MAX_COUNT=10**9
MAX_SEGMENTS=10000
MAX_EXPLICIT=100000

def sha(raw):return hashlib.sha256(raw).hexdigest()

def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out

def integer(x):return type(x) is int and -(2**63)<=x<2**63

def parse_int(token):
    if len(token)>20:raise ValueError("integer token budget")
    value=int(token)
    if not integer(value):raise ValueError("signed int64 required")
    return value

def refuse(_):raise ValueError("JSON floating values forbidden")

def load(raw):
    if type(raw) is not bytes or not 0<len(raw)<=MAX_BYTES:raise ValueError("bounded bytes required")
    return json.loads(raw,object_pairs_hook=unique,parse_int=parse_int,parse_float=refuse,parse_constant=refuse)

def decimal_fraction(s):
    if type(s) is not str or len(s)>100 or not re.fullmatch(r"[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+)(?:[eE][+-]?[0-9]{1,3})?",s):
        raise ValueError("bounded finite decimal string required")
    try:d=Decimal(s)
    except InvalidOperation as exc:raise ValueError("invalid decimal") from exc
    if abs(d.as_tuple().exponent)>1000:raise ValueError("decimal exponent budget")
    return Fraction(d)

def range_moments(start,step,count):
    if not integer(start) or not integer(step) or type(count) is not int or not 0<=count<=MAX_COUNT:
        raise ValueError("bounded arithmetic range required")
    if count and not integer(start+step*(count-1)):raise ValueError("range endpoint overflow")
    m=count-1
    # Faulhaber sums for 0..count-1; all arithmetic is exact.
    sums=(count,m*count//2,m*count*(2*m+1)//6,(m*count//2)**2,
          m*count*(2*m+1)*(3*m*m+3*m-1)//30)
    return tuple(sum(comb(p,j)*start**(p-j)*step**j*sums[j] for j in range(p+1)) for p in range(5))

def source_moments(plan):
    if type(plan) is not dict or set(plan)!={"segments","absolute_tolerance"}:
        raise ValueError("explicit source plan required")
    tol=decimal_fraction(plan["absolute_tolerance"])
    if tol<0 or tol>1:raise ValueError("tolerance outside [0,1]")
    segs=plan["segments"]
    if type(segs) is not list or not 0<len(segs)<=MAX_SEGMENTS:raise ValueError("segment budget")
    totals=[0]*5
    explicit=0
    for seg in segs:
        if type(seg) is not dict:raise ValueError("segment required")
        if set(seg)=={"start","step","count"}:
            item=range_moments(seg["start"],seg["step"],seg["count"])
        elif set(seg)=={"values"}:
            values=seg["values"]
            if type(values) is not list or any(not integer(v) for v in values):
                raise ValueError("explicit signed integer values required")
            explicit+=len(values)
            if explicit>MAX_EXPLICIT:raise ValueError("explicit value budget")
            item=tuple(sum(v**p for v in values) for p in range(5))
        else:raise ValueError("unknown segment")
        totals=[a+b for a,b in zip(totals,item)]
        if totals[0]>MAX_COUNT:raise ValueError("total count budget")
    return tuple(totals),tol

def excess(moments):
    n,s1,s2,s3,s4=moments
    if n==0:return None
    m2=n*s2-s1*s1
    if m2==0:return None
    if m2<0:raise ValueError("invalid second moment")
    m4=n**3*s4-4*n*n*s1*s3+6*n*s1*s1*s2-3*s1**4
    value=Fraction(m4,m2*m2)-3
    if value < -2:raise ValueError("invalid exact population kurtosis")
    return value

def ratio(x):
    return None if x is None else {"numerator":str(x.numerator),"denominator":str(x.denominator)}

def review(approved,observed,pin):
    if sha(approved)!=pin:raise ValueError("approved plan digest")
    moments,tol=source_moments(load(approved));wanted=excess(moments)
    actual=load(observed)
    if type(actual) is not dict or set(actual)!={"count","value"} or type(actual["count"]) is not int or actual["count"]<0:
        raise ValueError("explicit observed count and value required")
    token=actual["value"]
    if token is None:
        status="undefined";error=None;value=None
    elif type(token) is str and token in ("nan","inf","-inf"):
        status="nonfinite";error=None;value=None
    else:
        value=decimal_fraction(token);status="finite";error=None if wanted is None else abs(wanted-value)
    numerical_match=(wanted is None and status=="undefined") or (error is not None and error<=tol)
    return {"matched":actual["count"]==moments[0] and numerical_match,
            "approved_sha256":pin,"observed_sha256":sha(observed),"expected_count":moments[0],
            "observed_count":actual["count"],"expected_excess":ratio(wanted),"observed_status":status,
            "absolute_error":ratio(error),"outside_population_lower_bound":value is not None and value< -2-tol}

def read(path):
    with path.open("rb") as f:return f.read(MAX_BYTES+1)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("approved",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (ValueError,OSError,UnicodeError,RecursionError):p.exit(2,"exact kurtosis evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])

if __name__=="__main__":raise SystemExit(main())
