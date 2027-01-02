"""Exact leave-one-stage-out and paired-change audit of a pinned score CSV.

This is descriptive panel sensitivity, not causal inference or statistical CI.
"""
import argparse
from collections import defaultdict
import csv
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path

from rankdiff import load_rows

MAX_BYTES = 2 * 1024 * 1024


def audit(rows, before, after, scale=Fraction(1)):
    if before == after or not before or not after or scale <= 0:
        raise ValueError('distinct phases and positive display scale required')
    phases = {before: {}, after: {}}
    for (model, stage, phase, episode), (row, score) in rows.items():
        if phase not in phases:
            continue
        start = int(row['warmup_ticks'])
        key = model, stage, episode, start
        if key in phases[phase]:
            raise ValueError('duplicate paired identity')
        phases[phase][key] = score
    a, b = phases[before], phases[after]
    if not a or a.keys() != b.keys():
        raise ValueError('baseline/retest identities differ')
    models = sorted({k[0] for k in a})
    stages = sorted({k[1] for k in a})
    if len(stages) < 2 or len(stages) > 64 or len(models) > 256:
        raise ValueError('bounded panel of at least two stages required')
    cells = defaultdict(list)
    for key in sorted(a):
        cells[key[:2]].append((key[2:], a[key], b[key]))
    for s in stages:
        expected = tuple(pair[0] for pair in cells[models[0],s])
        if not expected or len({v[1] for v in expected}) != len(expected):
            raise ValueError('empty or duplicate stage starts')
        for m in models:
            if tuple(pair[0] for pair in cells[m,s]) != expected:
                raise ValueError('unbalanced model/stage/start roster')
    means, changes = {}, {}
    for m in models:
        means[m], changes[m] = {}, {}
        for s in stages:
            values = cells[m,s]
            means[m][s] = sum(v[2] for v in values) / len(values)
            diffs = [v[2]-v[1] for v in values]
            changes[m][s] = dict(pairs=len(diffs), improved=sum(d>0 for d in diffs),
                                  tied=sum(d==0 for d in diffs), declined=sum(d<0 for d in diffs),
                                  mean_change=str(sum(diffs)/len(diffs)))
    panels = []
    for removed in [None, *stages]:
        kept = [s for s in stages if s != removed]
        scores = {m:scale*sum(means[m][s] for s in kept)/len(kept) for m in models}
        # Competition rank; never use lexicographic names as a tie breaker.
        ranked = {m:dict(score=str(scores[m]),
                         rank=1+sum(v>scores[m] for v in scores.values())) for m in models}
        panels.append(dict(omitted=removed, stages=kept, stage_count=len(kept),
                           winners=[m for m in models if ranked[m]['rank']==1], models=ranked))
    diffs = [b[k]-a[k] for k in a]
    return dict(before=before, after=after, scale=str(scale), matched_pairs=len(diffs),
                improved=sum(d>0 for d in diffs), tied=sum(d==0 for d in diffs),
                declined=sum(d<0 for d in diffs), models=models, stages=stages,
                stage_changes=changes, panels=panels)


def capture(data, pin, before, after, scale):
    if len(data)>MAX_BYTES or hashlib.sha256(data).hexdigest()!=pin:
        raise ValueError('score CSV digest or size mismatch')
    rows = load_rows(io.StringIO(data.decode('utf-8'), newline=''))
    return dict(input_sha256=pin, source_rows=len(rows), **audit(rows,before,after,scale))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('csv', type=Path)
    p.add_argument('--require-sha256',required=True)
    p.add_argument('--before',required=True)
    p.add_argument('--after',required=True)
    p.add_argument('--scale',default='1')
    args=p.parse_args()
    try:
        with args.csv.open('rb') as f:
            data=f.read(MAX_BYTES+1)
        result=capture(data,args.require_sha256,args.before,args.after,Fraction(args.scale))
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError, OverflowError, csv.Error):
        print(json.dumps({'status':'unavailable'}))
        return 2
    print(json.dumps(result,sort_keys=True,indent=2))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
