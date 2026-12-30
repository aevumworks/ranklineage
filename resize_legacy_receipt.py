"""Check a bounded nearest-resize output against a declared legacy CPU sampling contract."""
import argparse, hashlib, json
from itertools import product
from math import prod
from fractions import Fraction
from pathlib import Path


def expected(shape, scales, values):
    # Exact positive binary-rational scales in the tested range. This is a
    # declared legacy CPU policy, not a normative interpretation of all opsets.
    if type(shape) is not list or not 1 <= len(shape) <= 4 or any(type(d) is not int or not 1 <= d <= 64 for d in shape):
        raise ValueError('bounded shape')
    if type(scales) is not list or len(scales) != len(shape) or any(type(s) not in (int,float) or s not in (.5,.75,1,1.25,1.5,2) for s in scales):
        raise ValueError('supported exact scales')
    if prod(shape)>65536 or type(values) is not list or len(values)!=prod(shape) or any(type(v) is not int or abs(v)>2**24 for v in values):
        raise ValueError('exact integer payload')
    ratios=list(map(Fraction,scales));out=[int(d*s) for d,s in zip(shape,ratios)]
    if not all(out) or prod(out)>65536:raise ValueError('bounded nonempty output')
    axes=[]
    for d,n,s in zip(shape,out,ratios):
        # floor for upsampling, ceil for downsampling; clamp at last element.
        axis=[]
        for i in range(n):
            p=Fraction(i)/s;q,r=divmod(p.numerator,p.denominator)
            axis.append(min(d-1,q+int(s<1 and r!=0)))
        axes.append(axis)
    result=[]
    for coord in product(*axes):
        offset=0
        for d,i in zip(shape,coord):offset=offset*d+i
        result.append(values[offset])
    return {'shape':out,'values':result}


def review(plan,observed):
    if type(plan) is not dict or set(plan)!={'shape','scales','values'}:raise ValueError('approved plan fields')
    a=expected(**plan)
    if type(observed) is not dict or set(observed)!={'shape','values'}:raise ValueError('observed fields')
    s=observed['shape'];v=observed['values']
    if type(s) is not list or not 1<=len(s)<=4 or any(type(d) is not int or d<1 for d in s) or prod(s)>65536 or type(v) is not list or len(v)!=prod(s) or any(type(x) is not int or abs(x)>2**24 for x in v):raise ValueError('exact complete coordinates')
    shape_matches=s==a['shape'];changed=sum(x!=y for x,y in zip(a['values'],v)) if shape_matches else None
    return {'matched':shape_matches and changed==0,'shape_matches':shape_matches,'changed_positions':changed,'expected_positions':len(a['values'])}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('observed',type=Path);p.add_argument('--require-plan-sha256',required=True);a=p.parse_args()
    def load(f):
        with f.open('rb') as r:b=r.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError('bounded input')
        return b
    try:
        x,y=load(a.plan),load(a.observed)
        if hashlib.sha256(x).hexdigest()!=a.require_plan_sha256:raise ValueError('plan digest mismatch')
        r=review(json.loads(x),json.loads(y))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'resize evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
