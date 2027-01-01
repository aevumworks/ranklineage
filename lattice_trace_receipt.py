"""Verify degree-preserving ring-lattice edge swaps against an approved node order."""
import argparse,hashlib,json
from collections import Counter
from pathlib import Path

def review(plan,trace):
    if type(plan) is not dict or set(plan)!={'order','edges'}:raise ValueError('explicit initial graph required')
    order=plan['order']
    if type(order) is not list or not 4<=len(order)<=512 or any(type(x) is not str or not x or len(x)>128 for x in order) or len(set(order))!=len(order):raise ValueError('bounded unique node order')
    pos={x:i for i,x in enumerate(order)};n=len(order)
    def edge(v):
        if type(v) is not list or len(v)!=2 or any(type(x) is not str or x not in pos for x in v) or v[0]==v[1]:raise ValueError('ordinary undirected edge required')
        return tuple(sorted(v,key=pos.__getitem__))
    def distance(e):
        d=abs(pos[e[0]]-pos[e[1]]);return min(d,n-d)
    def roster(rows):
        if type(rows) is not list or len(rows)>n*(n-1)//2:raise ValueError('bounded edge set')
        result={edge(e) for e in rows}
        if len(result)!=len(rows):raise ValueError('duplicate edge')
        return result
    start=roster(plan['edges']);state=start.copy();initial=sum(map(distance,start));current=initial
    if type(trace) is not dict or set(trace)!={'swaps','final_edges'} or type(trace['swaps']) is not list or len(trace['swaps'])>100000:raise ValueError('bounded accepted swap roster')
    bad=[];lengthening=0;delta_hash=hashlib.sha256()
    for k,swap in enumerate(trace['swaps']):
        if type(swap) is not dict or set(swap)!={'add','remove'} or len(swap['add'])!=2 or len(swap['remove'])!=2:raise ValueError('two-edge swap required')
        adds=roster(swap['add']);removes=roster(swap['remove'])
        before=Counter(v for e in removes for v in e);after=Counter(v for e in adds for v in e)
        if len(before)!=4 or before!=after or not removes<=state or adds&state:
            raise ValueError('swap does not preserve four distinct endpoint degrees or edge identity')
        delta=sum(map(distance,adds))-sum(map(distance,removes))
        if delta>0:bad.append(k);lengthening+=delta
        current+=delta;state.difference_update(removes);state.update(adds);delta_hash.update(f'{delta}\n'.encode())
    final=roster(trace['final_edges'])
    if current!=sum(map(distance,state)):raise ValueError('objective replay mismatch')
    return {'accepted':not bad and state==final,'swaps':len(trace['swaps']),'lengthening_swaps':len(bad),'lengthening_positions':bad,
            'lengthening_total':lengthening,'initial_ring_distance':initial,'final_ring_distance':current,
            'final_edges_match':state==final,'delta_sha256':delta_hash.hexdigest()}

def read(path):
    with Path(path).open('rb') as f:raw=f.read(8*1024*1024+1)
    if len(raw)>8*1024*1024:raise ValueError('file budget')
    return raw

def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:raise ValueError('duplicate field')
        result[k]=v
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan');p.add_argument('trace');p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('approved plan digest mismatch')
        r=review(json.loads(raw,object_pairs_hook=unique),json.loads(read(a.trace),object_pairs_hook=unique))
    except (OSError,ValueError,TypeError,KeyError,RecursionError):print(json.dumps({'status':'unavailable'}));return 2
    print(json.dumps(r,sort_keys=True));return int(not r['accepted'])
if __name__=='__main__':raise SystemExit(main())
