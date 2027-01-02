"""Exact rational interval for one explicit odd-root inequality family."""
from fractions import Fraction
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

def rational(value):
    if type(value) is not str or not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,11})(?:/[1-9][0-9]{0,11})?",value):
        raise ValueError("bounded rational string required")
    return Fraction(value)

def solve(degree,offset,op,branch):
    if type(degree) is not int or not 3<=degree<=31 or degree%2!=1 or op not in (">",">=","<","<=") or branch not in ("real","principal-real-domain"):
        raise ValueError("explicit odd degree, comparator and branch required")
    boundary=(-rational(offset))**degree
    lower=boundary if op in (">",">=") else None
    upper=boundary if op in ("<","<=") else None
    lc=op==">=";uc=op=="<="
    if branch=="principal-real-domain":
        # On the principal complex branch, negative real x has nonreal
        # nth root; this receipt only admits points with real expression.
        if lower is None or lower<0:
            lower=Fraction(0);lc=True
        if upper is not None and (upper<lower or (upper==lower and not(lc and uc))):
            return {"empty":True}
    return {"empty":False,"lower":None if lower is None else str(lower),"upper":None if upper is None else str(upper),"lower_closed":lc,"upper_closed":uc}

def contains(spec,x):
    if spec["empty"]:return False
    lo=spec["lower"];hi=spec["upper"]
    if lo is not None and (x<Fraction(lo) or (x==Fraction(lo) and not spec["lower_closed"])):return False
    if hi is not None and (x>Fraction(hi) or (x==Fraction(hi) and not spec["upper_closed"])):return False
    return True

def main(args=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("--plan-sha256",required=True);a=p.parse_args(args)
    try:
        with a.plan.open("rb") as f:raw=f.read(65537)
        if len(raw)>65536 or hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan size or digest")
        def unique(pairs):
            d={}
            for k,v in pairs:
                if k in d:raise ValueError("duplicate key")
                d[k]=v
            return d
        plan=json.loads(raw,object_pairs_hook=unique)
        if not isinstance(plan,dict) or set(plan)!={"degree","offset","op","branch"}:raise ValueError("plan shape")
        print(json.dumps(solve(**plan)));return 0
    except (ValueError,OSError,TypeError,RecursionError) as exc:
        print(json.dumps({"unavailable":str(exc)}));return 2
if __name__=="__main__":sys.exit(main())
