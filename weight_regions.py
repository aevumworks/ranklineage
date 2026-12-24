"""Exact three-stage weighted-arithmetic winner-region sensitivity, offline."""
import argparse
import csv
from fractions import Fraction as F
from collections import defaultdict
import json

from rankdiff import load_rows, grid, winners


def score(mean, point):
    x, y = point
    return x*mean[0] + y*mean[1] + (1-x-y)*mean[2]


def clip(poly, diff):
    """Intersect the convex simplex polygon with a closed score half-plane."""
    if not poly:
        return []
    out = []
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        av,bv = score(diff,a),score(diff,b)
        if (av >= 0) != (bv >= 0):
            t = av/(av-bv)
            out.append(tuple(x+t*(y-x) for x,y in zip(a,b)))
        if bv >= 0:
            out.append(b)
    # Keep a clockwise/counterclockwise ordered boundary, including degenerate
    # point or segment regions where a model may share a tie.
    return list(dict.fromkeys(out))


def area_share(poly):
    if len(poly) < 3:
        return F(0)
    return abs(sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(poly,poly[1:]+poly[:1])))


def regions(means):
    if not 1 <= len(means) <= 64 or any(len(v)!=3 for v in means.values()):
        raise ValueError("expected 1–64 models with exactly three stage means")
    groups = defaultdict(list)
    for model, mean in sorted(means.items()):
        groups[tuple(F(x) for x in mean)].append(model)
    result = []
    for vector, models in groups.items():
        poly = [(F(0),F(0)),(F(1),F(0)),(F(0),F(1))]
        for other in groups:
            if other != vector:
                poly = clip(poly,tuple(a-b for a,b in zip(vector,other)))
        result.append((models,poly,area_share(poly)))
    if sum(area for _,_,area in result) != 1:
        raise ValueError("winner region area conservation failed")
    return result


def stage_means(rows,phase):
    models,design,cells = grid(rows,phase)
    if len(design)!=3:
        raise ValueError("exactly three stages required")
    return list(design), {m:tuple(sum(cells[m,s].values())/len(design[s]) for s in design)
                          for m in models}


def assess(rows,phase):
    stages, means = stage_means(rows,phase)
    r=regions(means)
    return {"phase":phase,"stages":stages,
            "equal_weight_winners":winners({m:sum(v)/3 for m,v in means.items()}),
            "regions":[{"models":m,"simplex_area_share":str(a),
                        "vertices":[[str(x),str(y),str(1-x-y)] for x,y in p],
                        "status":"positive_area" if a else "boundary_only" if p else "never_maximizes"}
                       for m,p,a in r]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--phase",default="blind")
    a=p.parse_args()
    try:
        with open(a.csv,encoding="utf-8-sig",newline="") as f:
            result=assess(load_rows(f),a.phase)
    except (OSError,ValueError,UnicodeError,csv.Error) as e:
        p.exit(2,f"cannot compare: {e}\n")
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
