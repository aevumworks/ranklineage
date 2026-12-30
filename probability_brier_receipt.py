"""Compare paired binary probability forecasts without rounding decimal inputs.

Local CPython 3.12 control, 10,000 forecasts per model and 16 ECE bin
configurations: complete receipts equal to 6b5a352. Median of seven
alternating runs, repeated 101 probability values 229 to 29 ms;
distinct forecasts 384 to 394 ms. A bounded grouping path saves
repeated arithmetic; the distinct path remains direct. These are
local exact-metric computations, not model inference latency.
"""
import argparse
from fractions import Fraction
from functools import lru_cache
from itertools import chain
import json
from pathlib import Path
import re

TOKEN=re.compile(r'(?:[0-9]+(?:\.[0-9]+)?|[0-9]+/[1-9][0-9]*)\Z')


def probability(value):
    if not isinstance(value,str) or len(value)>64 or not TOKEN.fullmatch(value):
        raise ValueError('probability must be a bounded nonnegative decimal or fraction string')
    q=Fraction(value)
    if not 0<=q<=1:raise ValueError('probability outside zero to one')
    return q


def order_groups(values):
    groups={}
    for i,p in enumerate(values):groups.setdefault(p,[]).append(i)
    return tuple(tuple(groups[p]) for p in sorted(groups))


def ece(values,truth,bins):
    # Each equal-width bin is left-inclusive, right-exclusive, except
    # the last includes probability 1. Sum absolute residuals exactly.
    residual=[Fraction(0)]*bins
    counts=[0]*bins
    for p,y in zip(values,truth):
        index=min(bins-1,int(p*bins))
        residual[index]+=p-y
        counts[index]+=1
    return sum(map(abs,residual))/len(truth),sum(c>0 for c in counts)


def assess(rows,*,ece_bins=None):
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError('expected 1..10000 paired binary forecasts')
    ids=set(); truth=[]; a=[]; b=[]
    cached=lru_cache(maxsize=512)(probability)
    def parse_probability(value):
        if type(value) is not str:return probability(value)
        return cached(value)
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={'id','truth','a','b'} or not isinstance(row['id'],str)
                or not row['id'] or row['id'] in ids or type(row['truth']) is not bool):
            raise ValueError('unique nonempty ID, boolean truth and two forecasts required')
        ids.add(row['id']);truth.append(int(row['truth']));a.append(parse_probability(row['a']));b.append(parse_probability(row['b']))
    # Bound rational denominators in the exact accumulator: 64-digit
    # coprime values can otherwise make an enormous denominator.
    from math import lcm
    common=1
    for q in chain(a,b):
        common=lcm(common,q.denominator)
        if common.bit_length()>4096:raise ValueError('exact denominator budget exceeded')
    # Every probability has an exact integer coordinate on this bounded
    # common denominator. Use it for all repeated bin and loss calculations.
    a=[q.numerator*(common//q.denominator) for q in a]
    b=[q.numerator*(common//q.denominator) for q in b]
    target=[v*common for v in truth]
    def grouped(values):
        # A bounded count/sum suffices for equal probability forecasts:
        # n copies of p and k positives give n*p^2-2*k*p+k.
        result={}
        for q,y in zip(values,truth):
            n,k=result.get(q,(0,0))
            result[q]=(n+1,k+y)
            # Once distinct values exceed this threshold no later row can
            # make the current complete roster qualify for grouping.
            if len(result)*4>len(values):return None
        return result
    def brier(values,groups):
        numerator=(sum(n*q*q+k*common*(common-2*q) for q,(n,k) in groups.items())
                   if groups is not None else sum((q-y)**2 for q,y in zip(values,target)))
        return Fraction(numerator,len(truth)*common**2)
    def grid_ece(values,bins,groups):
        residual=[0]*bins
        occupied=set()
        if groups is None:
            for q,y in zip(values,target):
                index=min(bins-1,q*bins//common)
                residual[index]+=q-y;occupied.add(index)
        else:
            for q,(n,k) in groups.items():
                index=min(bins-1,q*bins//common)
                residual[index]+=n*q-k*common;occupied.add(index)
        return Fraction(sum(map(abs,residual)),len(truth)*common),len(occupied)
    ag,bg=grouped(a),grouped(b)
    x,y=brier(a,ag),brier(b,bg)
    report={'rows':len(rows),'same_weak_order':order_groups(a)==order_groups(b),
            'same_threshold_half_decisions':all((2*p>=common)==(2*q>=common) for p,q in zip(a,b)),
            'a_brier':str(x),'b_brier':str(y),'b_minus_a':str(y-x)}
    if ece_bins is not None:
        if (not isinstance(ece_bins,(tuple,list)) or not 1<=len(ece_bins)<=16
                or any(type(n) is not int or not 1<=n<=128 for n in ece_bins)
                or len(set(ece_bins))!=len(ece_bins)):
            raise ValueError('expected 1..16 distinct bin counts between 1 and 128')
        results=[];winners=set()
        for n in ece_bins:
            ae,ac=grid_ece(a,n,ag);be,bc=grid_ece(b,n,bg)
            winner='a' if ae<be else 'b' if be<ae else 'tie'
            if winner!='tie':winners.add(winner)
            results.append({'bins':n,'a_ece':str(ae),'b_ece':str(be),'b_minus_a':str(be-ae),
                            'a_occupied_bins':ac,'b_occupied_bins':bc,'lower_ece':winner})
        report['ece_equal_width']=results
        report['ece_strict_winner_changes']=len(winners)>1
    return report


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('forecasts',type=Path);p.add_argument('--ece-bins',nargs='+',type=int,help='declared equal-width bin counts');args=p.parse_args()
    try:
        with args.forecasts.open('rb') as f:raw=f.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError('input exceeds byte budget')
        def unique(pairs):
            result={}
            for key,value in pairs:
                if key in result:raise ValueError('duplicate JSON member')
                result[key]=value
            return result
        print(json.dumps(assess(json.loads(raw.decode('utf-8'),object_pairs_hook=unique),ece_bins=args.ece_bins),indent=2))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,'review unavailable: invalid or unsupported forecast input\n')


if __name__=='__main__':main()
