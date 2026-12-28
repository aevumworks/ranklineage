"""Exact binary mask threshold score from pinned truth and submitted RLE rows."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from strict_binary_rle import iter_intervals,validate_shape

MAX_BYTES=8*1024*1024
MAX_ROWS=4096
HEX=re.compile(r"[0-9a-f]{64}\Z")
ID=re.compile(r"[A-Za-z0-9_.:-]{1,128}\Z")


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def read(path):
    with Path(path).open("rb") as f:raw=f.read(MAX_BYTES+1)
    if not raw or len(raw)>MAX_BYTES:raise ValueError("bounded file required")
    return raw


def decode(raw):
    if not isinstance(raw,bytes) or not 0<len(raw)<=MAX_BYTES:raise ValueError("bounded JSON required")
    def pairs(fields):
        obj={}
        for key,value in fields:
            if key in obj:raise ValueError("duplicate JSON member")
            obj[key]=value
        return obj
    def invalid(_):raise ValueError("invalid number")
    return json.loads(raw.decode("utf-8"),object_pairs_hook=pairs,parse_constant=invalid)


def pin(raw,expected):
    if not isinstance(expected,str) or not HEX.fullmatch(expected) or digest(raw)!=expected:
        raise ValueError("receipt digest mismatch")


def rows(obj,kind):
    if not isinstance(obj,dict) or set(obj)!={"schema","rows"} or obj["schema"]!=f"ranklineage.binary-mask-{kind}.v1":
        raise ValueError("invalid declared raster roster")
    entries=obj["rows"]
    if not isinstance(entries,list) or not 1<=len(entries)<=MAX_ROWS:raise ValueError("bounded nonempty roster required")
    result={}
    for row in entries:
        if not isinstance(row,dict) or set(row)!={"id","height","width","rle"}:
            raise ValueError("exact mask row required")
        ident=row["id"]
        if not isinstance(ident,str) or not ID.fullmatch(ident) or ident in result:
            raise ValueError("invalid or duplicate row identity")
        h,w=row["height"],row["width"]
        validate_shape(row["rle"],h,w)
        result[ident]=(h,w,row["rle"])
    return result


def score(truth,prediction,pixels):
    """Sweep sorted half-open intervals; no raster allocation or floating point."""
    # Consume each validated source completely, even when its counterpart
    # is empty or ends earlier. A late malformed pair must not yield a score.
    truth=iter(truth);prediction=iter(prediction)
    true_area=pred_area=intersection=0
    a=next(truth,None);b=next(prediction,None)
    if a is not None:true_area+=a[1]-a[0]
    if b is not None:pred_area+=b[1]-b[0]
    while a is not None and b is not None:
        intersection+=max(0,min(a[1],b[1])-max(a[0],b[0]))
        a_end,b_end=a[1],b[1]
        if a_end<=b_end:
            a=next(truth,None)
            if a is not None:true_area+=a[1]-a[0]
        if b_end<=a_end:
            b=next(prediction,None)
            if b is not None:pred_area+=b[1]-b[0]
    for lo,hi in truth:true_area+=hi-lo
    for lo,hi in prediction:pred_area+=hi-lo
    union=true_area+pred_area-intersection
    tenths=10 if union==0 else sum(20*intersection>k*union for k in range(10,20))
    return {"tp":intersection,"fp":pred_area-intersection,"fn":true_area-intersection,
            "tn":pixels-union,"union":union,"score_tenths":tenths}


def review(reference_raw,prediction_raw,reference_pin,prediction_pin=None):
    pin(reference_raw,reference_pin)
    if prediction_pin is not None:pin(prediction_raw,prediction_pin)
    truth=rows(decode(reference_raw),"truth")
    prediction=rows(decode(prediction_raw),"prediction")
    if set(truth)!=set(prediction):raise ValueError("missing or unexpected image identity")
    outcomes=[]
    for idx,(ident,(h,w,runs)) in enumerate(truth.items()):
        ph,pw,pred=prediction[ident]
        if (h,w)!=(ph,pw):raise ValueError("raster dimensions differ")
        outcomes.append({"ordinal":idx,"id":ident,**score(iter_intervals(runs,h,w),iter_intervals(pred,h,w),h*w)})
    total=sum(r["score_tenths"] for r in outcomes)
    return {"scope":"strict_binary_mask_threshold_score","reference_sha256":reference_pin,
            "prediction_sha256":digest(prediction_raw),"rows":outcomes,
            "image_count":len(outcomes),"mean_score_exact":{"numerator":total,"denominator":10*len(outcomes)}}


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("reference");p.add_argument("prediction")
    p.add_argument("--require-reference-sha256",required=True)
    p.add_argument("--require-prediction-sha256")
    a=p.parse_args(argv)
    try:out=review(read(a.reference),read(a.prediction),a.require_reference_sha256,a.require_prediction_sha256)
    except (OSError,ValueError,TypeError,RecursionError,OverflowError):
        print("Invalid, unsupported, incomplete or unpinned mask roster; score unavailable.",file=sys.stderr)
        return 2
    print(json.dumps(out,sort_keys=True,indent=2));return 0


if __name__=="__main__":raise SystemExit(main())
