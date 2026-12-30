"""Exact bounded nonempty tensor oracle for ONNX opset-18 reduction intent."""
from fractions import Fraction
from itertools import product
from math import prod
import argparse,hashlib,json,re
from pathlib import Path

def expected(shape,values,axes,noop,keepdims,operation):
    if not isinstance(shape,list) or not 1<=len(shape)<=5 or any(type(d) is not int or d<1 for d in shape) or prod(shape)>100000:
        raise ValueError("bounded nonempty tensor shape required")
    if not isinstance(values,list) or len(values)!=prod(shape) or any(type(v) is not int or abs(v)>2**20 for v in values):
        raise ValueError("bounded exact integer fixture required")
    if type(noop) is not bool or type(keepdims) is not bool or operation not in ("ReduceMean","ReduceSum","ReduceMax"):
        raise ValueError("explicit reduction policy")
    n=len(shape)
    if axes is not None and (not isinstance(axes,list) or any(type(i) is not int or not -n<=i<n for i in axes)):
        raise ValueError("valid axes required")
    selected=[] if not axes else [i%n for i in axes]
    if len(selected)!=len(set(selected)):raise ValueError("duplicate axes")
    if not selected and noop:
        return {"shape":shape,"values":[str(v) for v in values]}
    selected=set(selected or range(n))
    output=[1 if i in selected else d for i,d in enumerate(shape)] if keepdims else [d for i,d in enumerate(shape) if i not in selected]
    groups={}
    for coord,v in zip(product(*(range(d) for d in shape)),values):
        key=tuple(0 if i in selected else x for i,x in enumerate(coord)) if keepdims else tuple(x for i,x in enumerate(coord) if i not in selected)
        groups.setdefault(key,[]).append(v)
    result=[]
    for key in sorted(groups):
        g=groups[key]
        value=Fraction(sum(g),len(g)) if operation=="ReduceMean" else Fraction(sum(g) if operation=="ReduceSum" else max(g))
        result.append(str(value))
    return {"shape":output,"values":result}

def compare(plan,observed):
    if type(plan) is not dict or set(plan)!={"shape","values","axes","noop","keepdims","operation"}:
        raise ValueError("explicit plan fields")
    if type(observed) is not dict or set(observed)!={"shape","values"}:
        raise ValueError("explicit output fields")
    a=expected(**plan)
    shape=observed["shape"];values=observed["values"]
    if not isinstance(shape,list) or len(shape)>5 or any(type(d) is not int or d<1 for d in shape) or prod(shape)>100000:
        raise ValueError("invalid output shape")
    if not isinstance(values,list) or len(values)!=prod(shape) or any(type(v) is not str or not re.fullmatch(r"-?[0-9]{1,50}(?:/[1-9][0-9]{0,49})?",v) for v in values):
        raise ValueError("invalid exact output")
    y=[Fraction(v) for v in values];x=[Fraction(v) for v in a["values"]]
    return {"matched":a["shape"]==shape and x==y,"shape_matches":a["shape"]==shape,
            "values_match":x==y,"expected_shape":a["shape"],"observed_shape":shape,
            "expected_values":a["values"],"observed_values":[str(v) for v in y]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path)
    p.add_argument("--require-plan-sha256",required=True);a=p.parse_args()
    def read(path):
        with path.open("rb") as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError("bounded receipt")
        return b
    try:
        x,y=read(a.plan),read(a.observed)
        if hashlib.sha256(x).hexdigest()!=a.require_plan_sha256:raise ValueError("plan changed")
        r=compare(json.loads(x),json.loads(y))
    except (ValueError,TypeError,OSError,RecursionError,ZeroDivisionError):p.exit(2,"reduction evidence unavailable\n")
    print(json.dumps({k:v for k,v in r.items() if k not in ("expected_values","observed_values")},sort_keys=True))
    return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
