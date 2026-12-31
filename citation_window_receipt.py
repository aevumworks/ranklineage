"""Exact unweighted citation disruption index with explicit temporal boundaries."""
from fractions import Fraction
from pathlib import Path
import argparse,hashlib,json,re
from scale_moments_receipt import unique,refuse_constant

def reference(plan):
    if type(plan) is not dict or set(plan)!={'times','edges','focal','cutoff','include_same_time'}:raise ValueError('explicit citation window')
    times,edges,focal,cutoff,include=(plan[k] for k in ('times','edges','focal','cutoff','include_same_time'))
    if type(times) is not dict or not 1<=len(times)<=10000 or any(type(k) is not str or not k or len(k)>256 or type(v) is not int or abs(v)>10**12 for k,v in times.items()):raise ValueError('bounded integer timestamp roster')
    if type(focal) is not str or focal not in times or type(cutoff) is not int or not times[focal]<=cutoff<=10**12 or type(include) is not bool:raise ValueError('explicit valid time window')
    if type(edges) is not list or len(edges)>100000:raise ValueError('edge budget')
    outgoing={k:set() for k in times}
    for pair in edges:
        if type(pair) is not list or len(pair)!=2 or any(type(x) is not str or x not in times for x in pair) or pair[0]==pair[1]:raise ValueError('ordinary directed citation edges')
        source,dest=pair
        if dest in outgoing[source]:raise ValueError('duplicate citation')
        outgoing[source].add(dest)
    prior=outgoing[focal];categories={'focal_only':[],'both':[],'prior_only':[]};excluded=[]
    for node in sorted(times):
        if node==focal:continue
        f=focal in outgoing[node];b=bool(prior & outgoing[node]);t=times[node]
        if not (f or b):continue
        if not ((times[focal]<=t if include else times[focal]<t) and t<=cutoff):excluded.append(node);continue
        categories['both' if f and b else 'focal_only' if f else 'prior_only'].append(node)
    numerator=len(categories['focal_only'])-len(categories['both']);denominator=sum(map(len,categories.values()))
    score=Fraction(numerator,denominator) if denominator else None
    return {'categories':categories,'excluded':excluded,'numerator':numerator,'denominator':denominator,'exact':str(score) if score is not None else None},score

def review(plan,actual):
    ref,score=reference(plan)
    if type(actual) is not dict or set(actual)!={'score'}:raise ValueError('actual score required')
    value=actual['score']
    if value is not None and (type(value) is not str or not re.fullmatch(r'-?[0-9]{1,3}\.[0-9]{2}',value)):raise ValueError('two-decimal score or null required')
    match=value is None if score is None else value is not None and abs(Fraction(value)-score)<=Fraction(1,200)
    return {**ref,'observed':value,'matched':match}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('plan',type=Path);p.add_argument('actual',type=Path);p.add_argument('--plan-sha256',required=True);a=p.parse_args()
    def read(path):
        with path.open('rb') as f:b=f.read(2*1024*1024+1)
        if len(b)>2*1024*1024:raise ValueError('byte budget')
        return b
    try:
        raw=read(a.plan)
        if hashlib.sha256(raw).hexdigest()!=a.plan_sha256:raise ValueError('plan pin')
        decode=lambda b:json.loads(b,object_pairs_hook=unique,parse_constant=refuse_constant)
        r=review(decode(raw),decode(read(a.actual)))
    except (ValueError,TypeError,OSError,RecursionError):p.exit(2,'citation evidence unavailable\n')
    print(json.dumps(r,sort_keys=True));return int(not r['matched'])
if __name__=='__main__':raise SystemExit(main())
