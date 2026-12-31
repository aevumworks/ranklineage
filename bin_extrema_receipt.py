"""Independent finite-integer binned extrema with explicit missing-value policy."""
import argparse
from bisect import bisect_right
import hashlib
import itertools
import json
from pathlib import Path
from scale_moments_receipt import unique, refuse_constant

def integer(x):
    return type(x) is int and abs(x)<=2**40

def reference(plan):
    if type(plan) is not dict or set(plan)!={'edges','points','values','missing'}:
        raise ValueError('explicit bin plan required')
    edges,points,values,policy=(plan[k] for k in ('edges','points','values','missing'))
    if policy not in ('propagate','omit') or type(edges) is not list or not 1<=len(edges)<=2:
        raise ValueError('one or two axes and explicit missing policy')
    for axis in edges:
        if type(axis) is not list or not 2<=len(axis)<=65 or not all(map(integer,axis)) or any(a>=b for a,b in zip(axis,axis[1:])):
            raise ValueError('strict integer edges')
    if type(points) is not list or type(values) is not list or len(points)!=len(values) or len(points)>100000:
        raise ValueError('bounded point/value roster')
    buckets={i:[] for i in itertools.product(*(range(len(e)-1) for e in edges))}
    excluded=0
    for point,value in zip(points,values):
        if type(point) is not list or len(point)!=len(edges) or not all(map(integer,point)) or (value is not None and not integer(value)):
            raise ValueError('integer point and integer/null values')
        if any(x<e[0] or x>e[-1] for x,e in zip(point,edges)):
            excluded+=1
            continue
        idx=tuple(min(bisect_right(e,x)-1,len(e)-2) for x,e in zip(point,edges))
        buckets[idx].append(value)
    rows=[]
    for idx,items in buckets.items():
        valid=[x for x in items if x is not None]
        usable=bool(valid) and (policy=='omit' or len(valid)==len(items))
        rows.append({'bin':list(idx),'count':len(items),'finite_count':len(valid),'min':min(valid) if usable else None,'max':max(valid) if usable else None})
    return rows,excluded

def review(plan,actual):
    expected,excluded=reference(plan)
    if type(actual) is not list or len(actual)!=len(expected):
        raise ValueError('complete ordered bin roster required')
    rows=[]
    for e,a in zip(expected,actual):
        if type(a) is not dict or set(a)!={'bin','min','max'} or type(a['bin']) is not list or not all(map(integer,a['bin'])) or a['bin']!=e['bin'] or any(a[k] is not None and not integer(a[k]) for k in ('min','max')):
            raise ValueError('ordered integer/null extrema required')
        rows.append({**e,'observed_min':a['min'],'observed_max':a['max'],'min_matches':a['min']==e['min'],'max_matches':a['max']==e['max']})
    return {'excluded':excluded,'rows':rows,'matched':all(r['min_matches'] and r['max_matches'] for r in rows)}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f: b=f.read(4*1024*1024+1)
        if len(b)>4*1024*1024:raise ValueError('byte budget')
        return b
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        decode=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=refuse_constant)
        result=review(decode(raw),decode(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'bin evidence unavailable\n')
    print(json.dumps(result,sort_keys=True));return int(not result['matched'])
if __name__=='__main__':raise SystemExit(main())
