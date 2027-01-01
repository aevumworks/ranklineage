"""Exact integer finite progression slicing and sequence identity receipt."""
import argparse
import hashlib
import json
from pathlib import Path


def integer(x):
    if type(x) is not int or x.bit_length()>1024:raise ValueError('bounded exact integer required')
    return x


def sequence(start,stop,step):
    start,stop,step=map(integer,(start,stop,step))
    if step==0:raise ValueError('nonzero step required')
    n=max(0,(stop-start+(step-1))//step) if step>0 else max(0,(start-stop+(-step-1))//(-step))
    return dict(count=n,first=start if n else None,last=start+(n-1)*step if n else None,step=step if n>=2 else None)


def slice_descriptor(plan):
    if type(plan) is not dict or set(plan)!={'range','slice'}:raise ValueError('expected range and slice')
    r,s=plan['range'],plan['slice']
    if type(r) is not list or len(r)!=3 or type(s) is not list or len(s)!=3:raise ValueError('three-part descriptors required')
    a,b,d=map(integer,r);length=sequence(a,b,d)['count']
    ss=[integer(x) if x is not None else None for x in s]
    i,j,k=slice(*ss).indices(length)
    return [a+i*d,a+j*d,d*k]


def expected(plan):
    return sequence(*slice_descriptor(plan))


def review(plan,actual):
    want=expected(plan)
    if type(actual) is not dict or set(actual)!={'range','declared_count'} or type(actual['range']) is not list or len(actual['range'])!=3:
        raise ValueError('actual descriptor and declared count required')
    got=sequence(*actual['range']);declared=integer(actual['declared_count'])
    if declared<0:raise ValueError('invalid observed count')
    changes=[k for k in want if want[k]!=got[k]]
    return dict(expected=want,actual=got,declared_count=declared,count_self_consistent=declared==got['count'],differences=changes,
                matched=not changes and declared==got['count'])


def read(path,pin=None):
    with Path(path).open('rb') as f:b=f.read(2*1024*1024+1)
    if len(b)>2*1024*1024 or (pin is not None and hashlib.sha256(b).hexdigest()!=pin):raise ValueError('plan pin or byte budget')
    return json.loads(b)


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('actual',nargs='?');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        plan=read(a.plan,a.plan_sha256)
        if a.actual is None:
            print(json.dumps(dict(range=slice_descriptor(plan),**expected(plan)),sort_keys=True));return 0
        r=review(plan,read(a.actual))
    except (ValueError,TypeError,OSError,OverflowError):p.exit(2,'range evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
