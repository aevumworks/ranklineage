import json,random
from sympy import Range,S,FiniteSet,__version__
from progression_overlap_receipt import overlap,review
from finite_range_slice_receipt import sequence


def observed_set(x):
    if x==S.EmptySet:return dict(count=0,first=None,last=None,step=None)
    if isinstance(x,Range):
        q=sequence(int(x.start),int(x.stop),int(x.step))
        if q['count'] and q['first']>q['last']:q['first'],q['last']=q['last'],q['first']
        if q['step'] is not None:q['step']=abs(q['step'])
        return q
    if isinstance(x,FiniteSet):
        v=sorted(map(int,x));d=v[1]-v[0] if len(v)>1 else None
        if len(v)>1 and any(b-a!=d for a,b in zip(v,v[1:])):raise ValueError('nonprogression result')
        return dict(count=len(v),first=v[0] if v else None,last=v[-1] if v else None,step=d)
    raise ValueError('unresolved result')


def study():
    rng=random.Random(127)
    pairs=[([-2,4,2],[1,13,3]),([0,10,2],[1,10,2]),([0,10,2],[2,10,4])]
    for i in range(216):
        items=[]
        for _ in range(2):
            a=rng.randrange(-15,16);step=rng.choice([-7,-5,-3,-2,-1,1,2,3,5,7]);n=rng.randrange(0,12);items.append([a,a+n*step,step])
        pairs.append(items)
    rows=[]
    for a,b in pairs:
        plan={'left':a,'right':b};wanted=overlap(a,b)
        control=sorted(set(range(*a))&set(range(*b)))
        assert wanted['count']==len(control) and wanted['first']==(control[0] if control else None) and wanted['last']==(control[-1] if control else None)
        if len(control)>1:assert all(y-x==wanted['step'] for x,y in zip(control,control[1:]))
        x,y=Range(*a),Range(*b)
        try:
            received=x.is_disjoint(y)
            if received not in (True,False):raise ValueError('unresolved disjoint')
            obs=dict(disjoint=bool(received),intersection=observed_set(x.intersect(y)))
            r=review(plan,obs);rows.append(dict(plan=plan,observed=obs,disjoint_matches=r['disjoint_matches'],intersection_matches=r['intersection_matches']))
        except (ValueError,TypeError,AttributeError,IndexError,OverflowError) as e:rows.append(dict(plan=plan,error=type(e).__name__))
    return dict(sympy=__version__,rows=rows,wrong_disjoint=sum(not r.get('disjoint_matches',True) for r in rows),wrong_intersection=sum(not r.get('intersection_matches',True) for r in rows),unavailable=sum('error' in r for r in rows))
if __name__=='__main__':print(json.dumps(study(),sort_keys=True,separators=(',',':')))
