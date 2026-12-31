"""Check prediction and effective-rank invariance against an approved paired roster."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from scale_moments_receipt import hex64,unique,refuse_constant

LIMIT=2*1024*1024
MAX_ROWS=10000

def identity(value):
    if type(value) is not str or not 1<=len(value)<=128:raise ValueError("bounded ID required")
    return value

def parse(raw):
    if type(raw) is not bytes or not 0<len(raw)<=LIMIT:raise ValueError("bounded JSON bytes required")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique,parse_constant=refuse_constant)

def number(token):
    return Fraction.from_float(hex64(token))

def roster(rows):
    if type(rows) is not list or not 1<=len(rows)<=MAX_ROWS:raise ValueError("bounded prediction roster")
    out={};dups=0
    for row in rows:
        if type(row) is not dict or set(row)!={"id","prediction_hex"}:raise ValueError("prediction record")
        ident=identity(row["id"]);value=number(row["prediction_hex"])
        if ident in out:dups+=1
        else:out[ident]=value
    return out,dups

def compare(plan_bytes,observed_bytes,pin):
    if hashlib.sha256(plan_bytes).hexdigest()!=pin:raise ValueError("approved plan pin mismatch")
    plan=parse(plan_bytes);actual=parse(observed_bytes)
    if type(plan) is not dict or set(plan)!={"expected_rank","absolute_tolerance_hex","predictions"}:
        raise ValueError("explicit rank, tolerance and paired predictions required")
    if type(actual) is not dict or set(actual)!={"rank","predictions"}:raise ValueError("observed fields")
    rank=plan["expected_rank"];other=actual["rank"]
    if any(type(x) is not int or not 0<=x<=100000 for x in (rank,other)):raise ValueError("rank required")
    tol=number(plan["absolute_tolerance_hex"])
    if not 0<=tol<=1:raise ValueError("bounded absolute tolerance required")
    wanted,duplicates=roster(plan["predictions"])
    if duplicates:raise ValueError("duplicate approved row ID")
    received,dups=roster(actual["predictions"])
    keys=wanted.keys()&received.keys()
    delta={i:abs(wanted[i]-received[i]) for i in keys}
    changed=sorted(i for i,d in delta.items() if d>tol)
    missing=sorted(wanted.keys()-received.keys());extra=sorted(received.keys()-wanted.keys())
    error=max(delta.values(),default=Fraction())
    return {"plan_sha256":pin,"observed_sha256":hashlib.sha256(observed_bytes).hexdigest(),
            "matched":rank==other and not (changed or missing or extra or dups),
            "rank_matches":rank==other,"expected_rank":rank,"observed_rank":other,
            "prediction_count":len(wanted),"observed_unique_count":len(received),"changed_ids":changed,
            "missing_ids":missing,"extra_ids":extra,"duplicate_occurrences":dups,
            "max_absolute_error_numerator":str(error.numerator),"max_absolute_error_denominator":str(error.denominator)}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:return f.read(LIMIT+1)
    try:r=compare(read(a.plan),read(a.observed),a.plan_sha256)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,"prediction invariance evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
