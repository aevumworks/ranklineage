"""Explicit single-batch/head Boolean attention mask expansion and zero-logit oracle."""
import argparse
import hashlib
import json
from fractions import Fraction
from pathlib import Path
from nullable_topk_receipt import _read

MAX_AXIS=1024
MAX_CELLS=262144

def expand(plan):
    if type(plan) is not dict or set(plan)!={"queries","keys","shape","values"}:
        raise ValueError("explicit mask, query and key shape")
    q,k,shape,values=(plan[x] for x in ("queries","keys","shape","values"))
    if (type(q) is not int or type(k) is not int or not 1<=q<=MAX_AXIS or not 1<=k<=MAX_AXIS or q*k>MAX_CELLS
        or type(shape) is not list or any(type(v) is not int or v<1 for v in shape)
        or type(values) is not list or any(type(v) is not bool for v in values)):
        raise ValueError("bounded Boolean mask")
    # Only the actual supported single-head/batch shape subset; no cache offset.
    if shape==[k]:rows=1
    elif len(shape) in (2,3,4) and all(x==1 for x in shape[:-2]) and shape[-2] in (1,q) and shape[-1]==k:
        rows=shape[-2]
    else:raise ValueError("unsupported single-head mask shape")
    if len(values)!=rows*k:raise ValueError("mask length")
    return {"shape":[q,k],"values":(values*q if rows==1 else list(values))}

def causal_allowed(plan):
    expanded=expand(plan)
    q,k=expanded["shape"];values=expanded["values"]
    return [[j for j in range(k) if j<=i and values[i*k+j]] for i in range(q)]

def uniform_values(plan,values):
    if type(values) is not list or len(values)!=plan["keys"] or any(type(x) is not int or not -2**24<=x<=2**24 for x in values):
        raise ValueError("bounded integer value vector")
    out=[]
    for keys in causal_allowed(plan):
        n=Fraction(sum(values[j] for j in keys),len(keys)) if keys else Fraction(0)
        out.append([n.numerator,n.denominator])
    return out

def review(plan,observed):
    expected=expand(plan)
    if type(observed) is not dict or set(observed)!={"shape","values"} or type(observed["shape"]) is not list or any(type(x) is not int for x in observed["shape"]) or type(observed["values"]) is not list or len(observed["values"])>MAX_CELLS or any(type(x) is not bool for x in observed["values"]):
        raise ValueError("explicit observed mask")
    return {"matched":observed==expected,"expected_shape":expected["shape"],"observed_shape":observed["shape"],
            "different_flat_indexes":[i for i,(a,b) in enumerate(zip(expected["values"],observed["values"])) if a!=b],
            "expected_cells":len(expected["values"]),"observed_cells":len(observed["values"])}

def review_uniform(plan,observed):
    if type(plan) is not dict or set(plan)!={"mask","value_vector"}:
        raise ValueError("explicit mask and value vector")
    expected=uniform_values(plan["mask"],plan["value_vector"])
    if type(observed) is not dict or set(observed)!={"shape","values"} or type(observed["shape"]) is not list or any(type(x) is not int for x in observed["shape"]):
        raise ValueError("explicit observed output shape")
    values=observed["values"]
    if type(values) is not list or len(values)>MAX_AXIS:raise ValueError("observed rational vector")
    fractions=[]
    for pair in values:
        if type(pair) is not list or len(pair)!=2 or any(type(v) is not int for v in pair) or not -(2**63)<=pair[0]<=2**63-1 or not 1<=pair[1]<=2**63-1:
            raise ValueError("observed rational pair")
        fractions.append(Fraction(*pair))
    shape=[1,1,len(expected),1]
    wrong=[i for i,(a,b) in enumerate(zip(expected,fractions)) if Fraction(*a)!=b]
    return {"matched":observed["shape"]==shape and len(fractions)==len(expected) and not wrong,
            "expected_shape":shape,"observed_shape":observed["shape"],"different_queries":wrong,
            "expected_queries":len(expected),"observed_queries":len(fractions)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan",type=Path);p.add_argument("observed",type=Path);p.add_argument("--plan-sha256",required=True)
    p.add_argument("--uniform-output",action="store_true");a=p.parse_args()
    try:
        raw,plan=_read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError("plan pin")
        _,observed=_read(a.observed);r=(review_uniform if a.uniform_output else review)(plan,observed)
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"mask evidence unavailable\n")
    print(json.dumps(r,sort_keys=True));return int(not r["matched"])
if __name__=="__main__":raise SystemExit(main())
