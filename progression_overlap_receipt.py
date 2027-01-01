"""Exact overlap of two finite integer progressions using congruence arithmetic."""
import argparse
import json
from math import gcd
from finite_range_slice_receipt import sequence,integer,read


def overlap(left,right):
    if any(type(r) is not list or len(r)!=3 for r in (left,right)):raise ValueError('three-part progression required')
    a=sequence(*left);b=sequence(*right)
    empty=dict(count=0,first=None,last=None,step=None)
    if not a['count'] or not b['count']:return empty
    x,z=min(a['first'],a['last']),min(b['first'],b['last']);s,t=abs(left[2]),abs(right[2]);lo=max(x,z);hi=min(max(a['first'],a['last']),max(b['first'],b['last']))
    if lo>hi:return empty
    g=gcd(s,t)
    if (z-x)%g:return empty
    mod=t//g;k=0 if mod==1 else ((z-x)//g*pow(s//g,-1,mod))%mod
    stride=s*mod;residue=x+s*k
    first=residue+(-((residue-lo)//stride))*stride
    if first>hi:return empty
    count=(hi-first)//stride+1
    return dict(count=count,first=first,last=first+(count-1)*stride,step=stride if count>=2 else None)


def review(plan,actual=None):
    if type(plan) is not dict or set(plan)!={'left','right'}:raise ValueError('two approved progressions required')
    exact=overlap(plan['left'],plan['right']);disjoint=exact['count']==0
    r=dict(expected=exact,expected_disjoint=disjoint)
    if actual is None:return r
    if type(actual) is not dict or set(actual)!={'disjoint','intersection'} or type(actual['disjoint']) is not bool:
        raise ValueError('explicit observed membership evidence required')
    intersection=actual['intersection']
    if type(intersection) is not dict or set(intersection)!={'count','first','last','step'}:raise ValueError('observed progression identity required')
    integer(intersection['count'])
    for key in ('first','last','step'):
        if intersection[key] is not None:integer(intersection[key])
    r.update(observed=actual,disjoint_matches=actual['disjoint']==disjoint,intersection_matches=intersection==exact)
    r['matched']=r['disjoint_matches'] and r['intersection_matches'];return r


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('actual',nargs='?');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:r=review(read(a.plan,a.plan_sha256),read(a.actual) if a.actual else None)
    except (ValueError,TypeError,OSError,OverflowError):p.exit(2,'progression evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int('matched' in r and not r['matched'])
if __name__=='__main__':raise SystemExit(main())
