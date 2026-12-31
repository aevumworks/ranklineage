"""Exact nonnegative integer Manders overlap coefficient acceptance."""
from fractions import Fraction
import argparse,hashlib,json,math
from pathlib import Path
from scale_moments_receipt import unique,refuse_constant,hex64


def reference(plan):
    if type(plan) is not dict or set(plan)!={"first","second","mask","absolute_tolerance_hex"}:
        raise ValueError("explicit channels, mask and tolerance required")
    a,b,m=(plan[k] for k in ("first","second","mask"))
    tol=hex64(plan["absolute_tolerance_hex"])
    if not 0<=tol<=1e-3:raise ValueError("bounded tolerance required")
    if any(type(v) is not list for v in (a,b,m)) or not 1<=len(a)==len(b)==len(m)<=100000:
        raise ValueError("bounded same-length flattened channels and mask")
    if any(type(x) is not int or not 0<=x<=2**32-1 for x in a+b) or any(type(x) is not bool for x in m):
        raise ValueError("nonnegative bounded integer samples and boolean mask required")
    dot=aa=bb=n=0
    for x,y,keep in zip(a,b,m):
        if keep:dot+=x*y;aa+=x*x;bb+=y*y;n+=1
    if not aa or not bb:raise ValueError("nonzero selected energies required")
    squared=Fraction(dot*dot,aa*bb)
    return {"selected":n,"dot":dot,"first_energy":aa,"second_energy":bb,"squared":str(squared),
            "overlap":math.sqrt(float(squared))},tol


def review(plan,capture):
    expected,tol=reference(plan)
    if type(capture) is not dict or set(capture)!={"overlap_hex"}:
        raise ValueError("actual overlap result required")
    if capture["overlap_hex"] is None:
        return {**expected,"matched":False,"status":"nonfinite","outside_unit_interval":None}
    actual=hex64(capture["overlap_hex"]);outside=not 0<=actual<=1
    matched=abs(actual-expected["overlap"])<=tol
    return {**expected,"matched":matched,
            "status":"matched" if matched else "outside" if outside else "different",
            "outside_unit_interval":outside}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError('byte budget')
        return b
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('pin mismatch')
        plan=json.loads(raw,object_pairs_hook=unique,parse_constant=refuse_constant);obs=json.loads(read(a.actual),object_pairs_hook=unique,parse_constant=refuse_constant);r=review(plan,obs)
    except (ValueError,TypeError,OSError,RecursionError,OverflowError):p.exit(2,'overlap evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
