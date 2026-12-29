"""Exact integer population excess kurtosis from independently pinned source segments."""
import argparse
import csv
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
MAX_CSV_BYTES=256*1024*1024
MAX_CSV_ROWS=10_000_000
MAX_RECORD_BYTES=1024*1024
MAX_COLUMNS=1024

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


def csv_source_moments(plan,path):
    """Hash exact bytes and compute moments during a single bounded read."""
    if type(plan) is not dict or set(plan)!={"column","null_policy","source_sha256","absolute_tolerance"}:
        raise ValueError("explicit CSV source plan required")
    column,policy,pin=plan["column"],plan["null_policy"],plan["source_sha256"]
    if type(column) is not str or not column or policy not in ("reject_empty","skip_empty") or type(pin) is not str or not re.fullmatch("[0-9a-f]{64}",pin):
        raise ValueError("invalid CSV column/null policy/source digest")
    tol=decimal_fraction(plan["absolute_tolerance"])
    if not 0<=tol<=1:raise ValueError("tolerance outside [0,1]")
    digest=hashlib.sha256()
    total_bytes=record_bytes=rows=skipped=0
    n=s1=s2=s3=s4=0
    with path.open("rb") as stream:
        def lines():
            nonlocal total_bytes,record_bytes
            while True:
                raw=stream.readline(MAX_RECORD_BYTES+1)
                if not raw:break
                total_bytes+=len(raw);record_bytes+=len(raw)
                if total_bytes>MAX_CSV_BYTES or record_bytes>MAX_RECORD_BYTES or b"\0" in raw:
                    raise ValueError("CSV byte/record budget or NUL")
                digest.update(raw)
                yield raw.decode("utf8")
        reader=csv.reader(lines(),strict=True)
        header=next(reader,None)
        if not header or len(header)>MAX_COLUMNS or len(set(header))!=len(header) or any(not key for key in header) or header[0].startswith("\ufeff") or column not in header:
            raise ValueError("invalid or missing CSV header")
        index=header.index(column);record_bytes=0
        for row in reader:
            rows+=1
            if rows>MAX_CSV_ROWS or len(row)!=len(header):
                raise ValueError("CSV row budget or width")
            record_bytes=0
            token=row[index]
            if token=="" and policy=="skip_empty":
                skipped+=1;continue
            if len(token)>20 or not re.fullmatch(r"[+-]?[0-9]+",token):
                raise ValueError("CSV selected value must be signed decimal integer")
            value=int(token)
            if not integer(value):raise ValueError("CSV signed int64 required")
            square=value*value
            n+=1;s1+=value;s2+=square;s3+=square*value;s4+=square*square
    if digest.hexdigest()!=pin:raise ValueError("CSV source digest mismatch")
    return (n,s1,s2,s3,s4),tol,{"source_sha256":pin,"source_bytes":total_bytes,"source_rows":rows,"skipped_empty":skipped}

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
    moments,tol=source_moments(load(approved))
    return review_moments(moments,tol,observed,pin)

def review_csv(approved,observed,pin,source):
    if sha(approved)!=pin:raise ValueError("approved plan digest")
    moments,tol,source_receipt=csv_source_moments(load(approved),source)
    result=review_moments(moments,tol,observed,pin)
    result.update(source_receipt)
    return result

def review_moments(moments,tol,observed,pin):
    wanted=excess(moments)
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
    p.add_argument("--require-approved-sha256",required=True)
    p.add_argument("--source-csv",type=Path);a=p.parse_args()
    try:
        approved,observed=read(a.approved),read(a.observed)
        r=review_csv(approved,observed,a.require_approved_sha256,a.source_csv) if a.source_csv is not None else review(approved,observed,a.require_approved_sha256)
    except (ValueError,OSError,UnicodeError,RecursionError,csv.Error):p.exit(2,"exact kurtosis evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])

if __name__=="__main__":raise SystemExit(main())
