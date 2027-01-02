"""Audit the pinned PlayBench panel with direct integer-cent arithmetic."""
import csv
from decimal import Decimal
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import sys

PIN='106fd41a487d2fba2033a343346bfb498967aba4faca6d1deb14caea7207a0f8'

def verify(data, receipt):
    if hashlib.sha256(data).hexdigest()!=PIN:
        raise ValueError('pinned source required')
    rows=list(csv.DictReader(io.StringIO(data.decode())))
    def score(row):
        n=Decimal(row['score'])*100
        if n!=int(n):
            raise ValueError('expected exact hundredths')
        return int(n)
    def key(row):
        return row['model'],row['stage'],row['episode'],row['warmup_ticks']
    original=[(key(row),score(row)) for row in rows if row['phase']=='evaluation']
    frozen=[(key(row),score(row)) for row in rows if row['phase']=='blind']
    if len(rows)!=360 or len(original)!=90 or len(frozen)!=90:
        raise ValueError('unexpected source size')
    a,b=dict(original),dict(frozen)
    if len(a)!=90 or a.keys()!=b.keys():
        raise ValueError('invalid matched roster')
    models=sorted({k[0] for k in a})
    stages=sorted({k[1] for k in a})
    if (receipt['input_sha256']!=PIN or receipt['source_rows']!=360 or receipt['matched_pairs']!=90
            or receipt['before']!='evaluation' or receipt['after']!='blind' or receipt['scale']!='2'
            or receipt['models']!=models or receipt['stages']!=stages or len(receipt['panels'])!=4):
        raise ValueError('receipt metadata mismatch')
    delta=[b[k]-a[k] for k in a]
    if [sum(x>0 for x in delta),sum(x==0 for x in delta),sum(x<0 for x in delta)] != [receipt[k] for k in ('improved','tied','declined')]:
        raise ValueError('paired sign mismatch')
    checked=0
    for omitted in [None,*stages]:
        panel=[p for p in receipt['panels'] if p['omitted']==omitted]
        if len(panel)!=1:
            raise ValueError('missing or duplicate panel')
        p=panel[0]
        keep=[s for s in stages if s!=omitted]
        totals={}
        for m in models:
            v=[c for k,c in frozen if k[0]==m and k[1] in keep]
            if len(v)!=3*len(keep):
                raise ValueError('unexpected balanced panel')
            totals[m]=sum(v)
        if p['stages']!=keep or set(p['models'])!=set(models) or p['stage_count']!=len(keep):
            raise ValueError('panel roster mismatch')
        expected_winners=sorted(m for m in models if totals[m]==max(totals.values()))
        if p['winners']!=expected_winners:
            raise ValueError('winner mismatch')
        for m,v in totals.items():
            result=p['models'][m]
            if Fraction(result['score'])!=Fraction(2*v,100*3*len(keep)) or result['rank']!=1+sum(t>v for t in totals.values()):
                raise ValueError('panel score/rank mismatch')
            checked+=1
    for m in models:
        for s in stages:
            diffs=[b[k]-a[k] for k in a if k[:2]==(m,s)]
            result=receipt['stage_changes'][m][s]
            if len(diffs)!=3 or result['pairs']!=3 or Fraction(result['mean_change'])!=Fraction(sum(diffs),300):
                raise ValueError('paired stage mean mismatch')
            if [result[k] for k in ('improved','tied','declined')]!=[sum(d>0 for d in diffs),sum(d==0 for d in diffs),sum(d<0 for d in diffs)]:
                raise ValueError('paired stage sign mismatch')
    return dict(pinned=True,matched_pairs=90,panel_rank_score_cells=checked,stage_pair_summaries=len(models)*len(stages))

if __name__=='__main__':
    try:
        data=Path(sys.argv[1]).read_bytes()
        r=json.loads(Path(sys.argv[2]).read_bytes())
        print(json.dumps(verify(data,r),sort_keys=True))
    except (OSError,IndexError,ValueError,KeyError,TypeError,ArithmeticError):
        sys.exit('pinned panel oracle unavailable or disagrees')
