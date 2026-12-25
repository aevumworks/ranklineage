"""Exact winner intervals when one group's per-example weight increases from 1."""
import argparse
from fractions import Fraction as F
import json


def intervals(support, hits, group):
    if (not isinstance(support, list) or not support or len(support) > 100
            or any(type(n) is not int or n <= 0 for n in support)):
        raise ValueError('support must contain positive integer counts')
    if type(group) is not int or not 0 <= group < len(support):
        raise ValueError('group index outside support')
    if not isinstance(hits, dict) or not hits or len(hits)>100:
        raise ValueError('expected a nonempty bounded model mapping')
    if any(not isinstance(m,str) or not m.strip() or not isinstance(h,list)
           or len(h)!=len(support) or any(type(k) is not int or not 0<=k<=n for k,n in zip(h,support))
           for m,h in hits.items()):
        raise ValueError('correct counts must match positive group support')
    # A model's weighted-accuracy numerator is a+b*w. The denominator
    # is identical across all models and strictly positive for w>=1.
    lines = {m:(sum(h)-h[group],h[group]) for m,h in hits.items()}
    result = {}
    for m,(a,b) in sorted(lines.items()):
        lo,hi = F(1),None
        for other,(c,d) in lines.items():
            if m == other:
                continue
            slope,offset = b-d,a-c
            if slope > 0:
                lo=max(lo,F(-offset,slope))
            elif slope < 0:
                bound=F(-offset,slope)
                hi=bound if hi is None else min(hi,bound)
            elif offset < 0:
                break
            if hi is not None and hi < lo:
                break
        else:
            # Closed intervals include ties. A singleton is a tie-only winner.
            result[m] = {'min_inclusive':str(lo),
                         'max_inclusive':None if hi is None else str(hi)}
    return {'group':group,'domain':'weight >= 1','winner_intervals':result}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('report',help='JSON containing support and hits arrays for the common evaluation set')
    p.add_argument('--group', type=int, help='zero-based group index; omit for all groups')
    args=p.parse_args()
    try:
        with open(args.report,encoding='utf-8') as f:
            r=json.load(f)
        groups=[args.group] if args.group is not None else range(len(r['support']))
        out=[intervals(r['support'],r['hits'],g) for g in groups]
        if not out:
            raise ValueError('empty group support')
    except (OSError, ValueError, TypeError, KeyError) as exc:
        p.exit(2, 'cannot evaluate: '+str(exc)+'\n')
    print(json.dumps(out,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
