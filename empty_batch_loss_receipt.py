"""Unweighted per-element loss receipt: a zero-size output is not a missing result."""
import argparse
from decimal import Decimal
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re

MAX_BYTES=8*1024*1024
MAX_BATCHES=4096
MAX_ELEMENTS=100000
DECIMAL=re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?\Z")


def shape_count(shape):
    if type(shape) is not list or len(shape)>16 or any(type(d) is not int or not 0<=d<=MAX_ELEMENTS for d in shape):
        raise ValueError("bounded literal tensor shape required")
    n=math.prod(shape)
    if n>MAX_ELEMENTS:
        raise ValueError("tensor element budget")
    return n


def valid_id(item):
    if type(item) is not dict or type(item.get("id")) is not str or not 1<=len(item["id"])<=128:
        raise ValueError("batch identity required")
    return item["id"]


def rational(v):
    if type(v) is not str or len(v)>256 or not DECIMAL.fullmatch(v):
        raise ValueError("finite fixed-decimal loss string required")
    return Fraction(Decimal(v))


def review(plan,observations):
    if type(plan) is not dict or set(plan)!={"batches"} or type(plan["batches"]) is not list or not 1<=len(plan["batches"])<=MAX_BATCHES:
        raise ValueError("approved batch roster required")
    if type(observations) is not list or len(observations)>MAX_BATCHES:
        raise ValueError("observations must be a bounded list")
    expected={}
    total=0
    for item in plan["batches"]:
        ident=valid_id(item)
        if set(item)!={"id","shape"} or ident in expected:
            raise ValueError("duplicate or malformed approved batch")
        n=shape_count(item["shape"])
        expected[ident]=(item["shape"],n)
        total+=n
    if total>MAX_ELEMENTS:
        raise ValueError("total element budget")
    got={}
    for item in observations:
        ident=valid_id(item)
        if ident in got:
            raise ValueError("duplicate observed batch")
        if item.get("state")=="unavailable":
            if set(item)!={"id","state"}:raise ValueError("unavailable observation has output fields")
        elif item.get("state")=="returned":
            if set(item)!={"id","state","shape","dtype","values"} or type(item["dtype"]) is not str or type(item["values"]) is not list:
                raise ValueError("returned observation fields")
            shape_count(item["shape"])
            if len(item["values"])>MAX_ELEMENTS:raise ValueError("observed element budget")
        else:
            raise ValueError("observation state")
        got[ident]=item
    differences=[]
    subtotal=Fraction(0)
    matched_count=0
    zero_batches=0
    seen_values=0
    for ident,(shape,n) in expected.items():
        item=got.get(ident)
        if item is None:
            differences.append({"id":ident,"reason":"missing"})
            continue
        if item["state"]=="unavailable":
            differences.append({"id":ident,"reason":"unavailable"})
            continue
        if item["shape"]!=shape or item["dtype"]!="float32" or len(item["values"])!=n:
            differences.append({"id":ident,"reason":"shape_dtype_or_count"})
            continue
        seen_values+=n
        if seen_values>MAX_ELEMENTS:raise ValueError("observed element budget")
        subtotal+=sum((rational(v) for v in item["values"]),Fraction(0))
        matched_count+=n
        zero_batches+=int(n==0)
    for ident in got.keys()-expected.keys():
        differences.append({"id":ident,"reason":"unexpected"})
    differences.sort(key=lambda x:(x["id"],x["reason"]))
    matched=not differences
    metric_state="unavailable" if not matched else "defined" if total else "undefined_empty"
    return {"matched":matched,"expected_batches":len(expected),"observed_batches":len(got),
            "expected_elements":total,"matched_elements":matched_count,
            "verified_zero_element_batches":zero_batches,"differences":differences[:32],
            "difference_count":len(differences),"metric_state":metric_state,
            "loss_sum":str(subtotal) if matched else None,
            "loss_mean":str(subtotal/total) if matched and total else None}


def unique_object(pairs):
    out={}
    for k,v in pairs:
        if k in out:raise ValueError("duplicate JSON key")
        out[k]=v
    return out


def read(path):
    with path.open("rb") as f:
        raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES:raise ValueError("input budget")
    return raw


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path)
    p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True)
    a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.require_plan_sha256:raise ValueError("unapproved plan")
        got=read(a.observed)
        result=review(json.loads(raw,object_pairs_hook=unique_object),json.loads(got,object_pairs_hook=unique_object))
        result["plan_sha256"]=a.require_plan_sha256
        result["observed_sha256"]=hashlib.sha256(got).hexdigest()
    except (ValueError,TypeError,OSError,UnicodeError,RecursionError):
        p.exit(2,"loss evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__=="__main__":
    raise SystemExit(main())
