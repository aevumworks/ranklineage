"""Bounded independent Softmax opset-11 versus opset-13 output reference."""
from itertools import product
from math import exp,prod
import argparse,hashlib,json
from pathlib import Path

def expected(shape,values,axis,opset):
    if not isinstance(shape,list) or not 2<=len(shape)<=5 or any(type(d) is not int or d<1 for d in shape) or prod(shape)>100000:
        raise ValueError("bounded nonempty rank 2-5 required")
    if not isinstance(values,list) or len(values)!=prod(shape) or any(type(v) not in (int,float) or not -1000<=v<=1000 for v in values):
        raise ValueError("bounded finite input required")
    if type(opset) is not int or opset not in (11,13):raise ValueError("explicit supported opset")
    n=len(shape)
    if axis is None:axis=1 if opset==11 else -1
    if type(axis) is not int or not -n<=axis<n:raise ValueError("valid axis required")
    axis%=n;groups={}
    for i,coord in enumerate(product(*(range(d) for d in shape))):
        key=coord[:axis] if opset==11 else coord[:axis]+coord[axis+1:]
        groups.setdefault(key,[]).append(i)
    out=[None]*len(values)
    for ids in groups.values():
        peak=max(values[i] for i in ids)
        e=[exp(values[i]-peak) for i in ids]
        total=sum(e)
        for i,v in zip(ids,e):out[i]=v/total
    return {"shape":shape,"values":out,"effective_axis":axis,"normalization_groups":len(groups)}

def review(plan,observed):
    if type(plan) is not dict or set(plan)!={"shape","values","axis","opset"}:raise ValueError("approved plan fields")
    a=expected(**plan)
    if type(observed) is not dict or set(observed)!={"shape","values"}:raise ValueError("captured output fields")
    b=observed["values"]
    if not isinstance(b,list) or len(b)!=len(a["values"]) or any(type(v) not in (int,float) or not 0<=v<=1 for v in b):
        raise ValueError("complete finite probability roster required")
    if not isinstance(observed["shape"],list) or any(type(d) is not int for d in observed["shape"]):raise ValueError("explicit shape required")
    error=max(abs(x-y) for x,y in zip(a["values"],b))
    return {"matched":a["shape"]==observed["shape"] and error<=1e-6,
            "shape_matches":a["shape"]==observed["shape"],"max_abs_error":error,
            "normalization_groups":a["normalization_groups"]}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError("bounded receipt")
        return b
    try:
        x,y=read(a.plan),read(a.observed)
        if hashlib.sha256(x).hexdigest()!=a.require_plan_sha256:raise ValueError("plan changed")
        r=review(json.loads(x),json.loads(y))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,"softmax evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
