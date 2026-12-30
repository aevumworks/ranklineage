"""Compare paired binary probability forecasts without rounding decimal inputs."""
import argparse
from fractions import Fraction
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
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={'id','truth','a','b'} or not isinstance(row['id'],str)
                or not row['id'] or row['id'] in ids or type(row['truth']) is not bool):
            raise ValueError('unique nonempty ID, boolean truth and two forecasts required')
        ids.add(row['id']);truth.append(int(row['truth']));a.append(probability(row['a']));b.append(probability(row['b']))
    # Bound rational denominators in the exact accumulator: 64-digit
    # coprime values can otherwise make an enormous denominator.
    from math import lcm
    common=1
    for q in a+b:
        common=lcm(common,q.denominator)
        if common.bit_length()>4096:raise ValueError('exact denominator budget exceeded')
    # Every probability has an exact integer coordinate on this bounded
    # common denominator. Use it for all repeated bin and loss calculations.
    a=[q.numerator*(common//q.denominator) for q in a]
    b=[q.numerator*(common//q.denominator) for q in b]
    target=[v*common for v in truth]
    def brier(values):
        return Fraction(sum((q-y)**2 for q,y in zip(values,target)),len(truth)*common**2)
    def grid_ece(values,bins):
        residual=[0]*bins
        occupied=set()
        for q,y in zip(values,target):
            index=min(bins-1,q*bins//common)
            residual[index]+=q-y;occupied.add(index)
        return Fraction(sum(map(abs,residual)),len(truth)*common),len(occupied)
    x,y=brier(a),brier(b)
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
            ae,ac=grid_ece(a,n);be,bc=grid_ece(b,n)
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
