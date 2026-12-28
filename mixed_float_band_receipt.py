"""Independent exact tolerance comparison for finite IEEE binary16/32/64 observations."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import struct
from fractions import Fraction

MAX_BYTES=8*1024*1024
MAX_ROWS=100_000
SCHEMA="ranklineage.mixed-float-band.v1"
FORMATS={"binary16":(">e",4),"binary32":(">f",8),"binary64":(">d",16)}


def sha(raw):return hashlib.sha256(raw).hexdigest()


def decode(kind,bits):
    if type(kind) is not str or kind not in FORMATS:raise ValueError("unsupported binary format")
    fmt,width=FORMATS[kind]
    if type(bits) is not str or len(bits)!=width or not re.fullmatch("[0-9a-f]+",bits):
        raise ValueError("canonical big-endian IEEE hex")
    v=struct.unpack(fmt,bytes.fromhex(bits))[0]
    if not math.isfinite(v):raise ValueError("finite comparison required")
    return Fraction(*v.as_integer_ratio())


def tolerance(x):
    if type(x) is not str or not re.fullmatch(r"(?:0|[1-9][0-9]{0,18})(?:\.[0-9]{1,24})?",x):
        raise ValueError("nonnegative bounded decimal tolerance")
    return Fraction(x)


def compare(a,b,relative,absolute):
    return abs(a-b)<=max(abs(a)*relative,absolute)


def parse(raw):
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError("duplicate member")
            d[k]=v
        return d
    if len(raw)>MAX_BYTES:raise ValueError("evidence budget")
    return json.loads(raw.decode("utf8"),object_pairs_hook=unique)


def rows(raw,fields):
    obj=parse(raw)
    if (type(obj) is not dict or set(obj)!={"schema","rows"} or obj["schema"]!=SCHEMA
            or type(obj["rows"]) is not list or not 1<=len(obj["rows"])<=MAX_ROWS):
        raise ValueError("manifest schema")
    d={}
    for row in obj["rows"]:
        if type(row) is not dict or set(row)!={"id",*fields} or type(row["id"]) is not str or not re.fullmatch("[A-Za-z0-9_-]{1,128}",row["id"]) or row["id"] in d:
            raise ValueError("unique row identity")
        d[row["id"]]=row
    return d


def review(approved,observed,pin):
    if sha(approved)!=pin:raise ValueError("source pin")
    a=rows(approved,("dtype","bits","rel","abs"));b=rows(observed,("dtype","bits"))
    refs={k:(decode(r["dtype"],r["bits"]),tolerance(r["rel"]),tolerance(r["abs"])) for k,r in a.items()}
    values={k:decode(r["dtype"],r["bits"]) for k,r in b.items()}
    rejected=[]
    for i,(k,(v,rel,absolute)) in enumerate(refs.items()):
        if k not in values:rejected.append({"approved_ordinal":i,"reason":"missing"})
        elif not compare(v,values[k],rel,absolute):rejected.append({"approved_ordinal":i,"reason":"outside_band"})
    extra=len(values.keys()-refs.keys())
    return {"matched":not rejected and not extra,"approved_sha256":pin,"observed_sha256":sha(observed),
            "approved_rows":len(a),"observed_rows":len(b),"unexpected_rows":extra,"rejected":rejected}


def read(p):
    with p.open("rb") as f:return f.read(MAX_BYTES+1)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("approved",type=Path);p.add_argument("observed",type=Path);p.add_argument("--require-approved-sha256",required=True);a=p.parse_args()
    try:r=review(read(a.approved),read(a.observed),a.require_approved_sha256)
    except (ValueError,OSError,TypeError,RecursionError,OverflowError):p.exit(2,"mixed-float tolerance evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
