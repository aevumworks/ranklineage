"""Review a delivered CSV's complete grid, counts, finite counts and extrema."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
from bin_extrema_receipt import reference,integer
from scale_moments_receipt import unique,refuse_constant

NUM=re.compile(r"-?(?:0|[1-9][0-9]*)\Z")
def as_int(s):
    if not isinstance(s,str) or len(s)>16 or not NUM.fullmatch(s):raise ValueError("expected integer cell")
    v=int(s)
    if not integer(v):raise ValueError("integer out of bounds")
    return v

def review(plan,raw):
    expected,excluded=reference(plan)
    dim=len(plan["edges"])
    header=[f"bin_{i}" for i in range(dim)]+["count","finite_count","min","max"]
    if not isinstance(raw,bytes) or len(raw)>4*1024*1024:raise ValueError("bounded CSV")
    reader=csv.reader(io.StringIO(raw.decode("utf-8-sig"),newline=""),strict=True)
    if next(reader,None)!=header:raise ValueError("exact header required")
    actual={}
    for row in reader:
        if len(row)!=len(header):raise ValueError("wrong row width")
        k=tuple(as_int(s) for s in row[:dim])
        if k in actual:raise ValueError("duplicate bin")
        c,f=map(as_int,row[dim:dim+2])
        if not 0<=f<=c:raise ValueError("invalid counts")
        a,b=(None if s=="" else as_int(s) for s in row[dim+2:])
        actual[k]={"count":c,"finite_count":f,"min":a,"max":b}
        if len(actual)>4096:raise ValueError("bin roster bound")
    want={tuple(x["bin"]):{k:x[k] for k in ("count","finite_count","min","max")} for x in expected}
    missing=sorted(want.keys()-actual.keys());extra=sorted(actual.keys()-want.keys())
    differences=[{"bin":list(k),"fields":[f for f in want[k] if want[k][f]!=actual[k][f]]}
                 for k in sorted(want.keys()&actual.keys()) if want[k]!=actual[k]]
    return {"matched":not(missing or extra or differences),"missing_bins":[list(k) for k in missing],
            "extra_bins":[list(k) for k in extra],"differences":differences,"expected_excluded":excluded}

def read(path):
    with Path(path).open("rb") as f:raw=f.read(4*1024*1024+1)
    if len(raw)>4*1024*1024:raise ValueError("file byte limit")
    return raw

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan");p.add_argument("csv");p.add_argument("--plan-sha256",required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        result=review(json.loads(raw,object_pairs_hook=unique,parse_constant=refuse_constant),read(a.csv))
    except (OSError,ValueError,TypeError,RecursionError,csv.Error):print(json.dumps({"status":"unavailable"}));return 2
    print(json.dumps(result,sort_keys=True));return int(not result["matched"])
if __name__=="__main__":raise SystemExit(main())
