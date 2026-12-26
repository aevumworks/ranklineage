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


def assess(rows):
    if not isinstance(rows,list) or not 1<=len(rows)<=10000:
        raise ValueError('expected 1..10000 paired binary forecasts')
    ids=set(); truth=[]; a=[]; b=[]
    for row in rows:
        if (not isinstance(row,dict) or set(row)!={'id','truth','a','b'} or not isinstance(row['id'],str)
                or not row['id'] or row['id'] in ids or type(row['truth']) is not bool):
            raise ValueError('unique nonempty ID, boolean truth and two forecasts required')
        ids.add(row['id']);truth.append(int(row['truth']));a.append(probability(row['a']));b.append(probability(row['b']))
    def brier(values):return sum((q-y)**2 for q,y in zip(values,truth))/len(truth)
    # Bound rational denominators in the exact accumulator: 64-digit
    # coprime values can otherwise make an enormous denominator.
    from math import lcm
    common=1
    for q in a+b:
        common=lcm(common,q.denominator)
        if common.bit_length()>4096:raise ValueError('exact denominator budget exceeded')
    x,y=brier(a),brier(b)
    return {'rows':len(rows),'same_weak_order':order_groups(a)==order_groups(b),
            'same_threshold_half_decisions':all((p>=Fraction(1,2))==(q>=Fraction(1,2)) for p,q in zip(a,b)),
            'a_brier':str(x),'b_brier':str(y),'b_minus_a':str(y-x)}


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('forecasts',type=Path);args=p.parse_args()
    try:
        with args.forecasts.open('rb') as f:raw=f.read(8*1024*1024+1)
        if len(raw)>8*1024*1024:raise ValueError('input exceeds byte budget')
        def unique(pairs):
            result={}
            for key,value in pairs:
                if key in result:raise ValueError('duplicate JSON member')
                result[key]=value
            return result
        print(json.dumps(assess(json.loads(raw.decode('utf-8'),object_pairs_hook=unique)),indent=2))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,'review unavailable: invalid or unsupported forecast input\n')


if __name__=='__main__':main()
