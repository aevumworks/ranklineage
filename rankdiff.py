"""RankLineage: exact offline counterfactuals for a compatible benchmark CSV pair."""
import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from itertools import combinations, product
import json
from math import prod

KEY = ("model","stage","phase","episode")
REQUIRED = {*KEY,"warmup_ticks","score"}
METHODS = ("harmonic","arithmetic")


def load_rows(f):
    reader = csv.DictReader(f, strict=True)
    header = reader.fieldnames or []
    if len(set(header)) != len(header) or not REQUIRED.issubset(header):
        raise ValueError("missing or duplicated CSV fields")
    result = {}
    for row in reader:
        if None in row or any(v is None for v in row.values()):
            raise ValueError("ragged CSV record")
        identity = tuple(row[k] for k in KEY)
        if not all(v and v == v.strip() for v in identity) or identity in result:
            raise ValueError("empty or duplicate run identity: " + repr(identity))
        try:
            if not row["warmup_ticks"].isascii() or not row["warmup_ticks"].isdigit():
                raise ValueError("expected unsigned warmup tick")
            number = Decimal(row["score"])
            if not number.is_finite() or number < 0 or abs(number.as_tuple().exponent) > 30:
                raise ValueError("negative, non-finite or excessively precise score")
            score = Fraction(number)
        except InvalidOperation as exc:
            raise ValueError("invalid decimal score") from exc
        result[identity] = (row,score)
    return result


def grid(rows, phase):
    cells = defaultdict(dict)
    for (model,stage,row_phase,_), (row,score) in rows.items():
        if row_phase != phase:
            continue
        start = int(row["warmup_ticks"])
        if start in cells[model,stage]:
            raise ValueError("multiple episodes for same model, stage and start")
        cells[model,stage][start] = score
    models = sorted({m for (m,_) in cells})
    designs = {s:tuple(sorted(v)) for (m,s),v in cells.items() if models and m == models[0]}
    if not designs or any(tuple(sorted(cells.get((m,s),{}))) != starts
                          for m in models for s,starts in designs.items()
                          ) or any(s not in designs for _,s in cells):
        raise ValueError("selected phase does not have one balanced common stage/start design")
    return models,dict(sorted(designs.items())),cells


def aggregate(ms, method):
    if not ms:
        raise ValueError("empty stage mean set")
    if method == "arithmetic":
        return sum(ms)/len(ms)
    if method == "harmonic":
        return Fraction(0) if 0 in ms else Fraction(len(ms),1)/sum(1/x for x in ms)
    raise ValueError("unknown aggregation")


def ranking(data, method, roster, omitted=None):
    _,design,cells = data
    omitted = omitted or {}
    result = {}
    for model in roster:
        means = []
        for stage,starts in design.items():
            values = [cells[model,stage][s] for s in starts if s != omitted.get(stage)]
            means.append(sum(values)/len(values))
        result[model] = aggregate(means,method)
    return result


def winners(scores):
    top=max(scores.values(),default=None)
    return sorted(m for m,v in scores.items() if v == top)


def compare_order(a,b):
    shared=sorted(set(a)&set(b))
    result = {"eligible_pairs":len(shared)*(len(shared)-1)//2,"reversals":[],"ties_formed":[],"ties_broken":[]}
    for x,y in combinations(shared,2):
        old,new=a[x]-a[y],b[x]-b[y]
        if old*new<0:
            result["reversals"].append([x,y])
        elif old and not new:
            result["ties_formed"].append([x,y])
        elif not old and new:
            result["ties_broken"].append([x,y])
    return result


def compare_order_counts(a,b):
    """Exact pair counts without materializing pair identities (O(n log n))."""
    shared=a.keys()&b.keys()
    rows=sorted((a[m],b[m]) for m in shared)
    scores=sorted({new for _,new in rows})
    ranks={v:i+1 for i,v in enumerate(scores)}
    tree=[0]*(len(scores)+1)

    def prefix(i):
        count=0
        while i:
            count+=tree[i]
            i-=i&-i
        return count

    def add(i):
        while i<len(tree):
            tree[i]+=1
            i+=i&-i

    def pairs(counts):
        return sum(n*(n-1)//2 for n in counts.values())

    old_ties=pairs(Counter(old for old,_ in rows))
    new_ties=pairs(Counter(new for _,new in rows))
    joint_ties=pairs(Counter(rows))
    seen=reversals=0
    i=0
    while i<len(rows):
        j=i+1
        while j<len(rows) and rows[j][0]==rows[i][0]:
            j+=1
        # Query one whole equal-old group before inserting it. Strictly
        # greater new scores are reversals; equal values are not.
        for k in range(i,j):
            reversals+=seen-prefix(ranks[rows[k][1]])
        for k in range(i,j):
            add(ranks[rows[k][1]])
        seen+=j-i
        i=j
    return {"eligible_pairs":len(rows)*(len(rows)-1)//2,
            "reversal_count":reversals,"ties_formed_count":new_ties-joint_ties,
            "ties_broken_count":old_ties-joint_ties}


def _omission_support(data, pairs):
    """Count exact reversals and ties with reused leave-one-out stage means."""
    _, design, cells = data
    support = {tuple(p): 0 for p in pairs}
    ties = dict.fromkeys(support, 0)
    count = prod(map(len, design.values()))
    if count > 10000:
        raise ValueError("over 10000 matched omissions; use --no-omissions")
    if not support:
        return {"subsets":count,"old_rows_formula_reversals":[]}

    # Only the models in the requested contrasts can affect these counts.
    models = sorted({m for pair in support for m in pair})
    cached = {}
    for m in models:
        stages = []
        for stage, starts in design.items():
            scores = cells[m,stage]
            total = sum(scores[s] for s in starts)
            means = [(total-scores[s])/(len(starts)-1) for s in starts]
            stages.append([(v, None if not v else 1/v) for v in means])
        cached[m] = stages

    # The arithmetic divisor and harmonic numerator are the same for
    # both models. Compare totals and reversed reciprocal totals directly.
    def sign(a,b):
        return (a>b)-(a<b)
    for positions in product(*(range(len(starts)) for starts in design.values())):
        sums = {}
        for m in models:
            selected = [stage[i] for stage,i in zip(cached[m],positions)]
            arithmetic = sum(v for v,_ in selected)
            reciprocal = None if any(r is None for _,r in selected) else sum(r for _,r in selected)
            sums[m] = (arithmetic,reciprocal)
        for x,y in support:
            ax,hx=sums[x]
            ay,hy=sums[y]
            # A zero stage gives harmonic score zero, not an infinite Fraction.
            harmonic = (sign(hy,hx) if hx is not None and hy is not None else
                        sign(hx is not None,hy is not None))
            d=harmonic*sign(ax,ay)
            support[x,y] += d < 0
            ties[x,y] += d == 0
    return {"subsets":count,"old_rows_formula_reversals":[
        {"pair":list(k),"reversed_subsets":n,"tied_subsets":ties[k]} for k,n in support.items()]}


def assess(old,new,phase,with_omissions=True,counts_only=False):
    if counts_only and with_omissions:
        raise ValueError("counts-only mode excludes omission pair identities")
    shared_keys=set(old)&set(new)
    changed={k for k in shared_keys if old[k][0] != new[k][0]}
    score_changes={k for k in changed if old[k][1] != new[k][1]}
    start_changes={k for k in changed if int(old[k][0]["warmup_ticks"]) != int(new[k][0]["warmup_ticks"])}
    a,b=grid(old,phase),grid(new,phase)
    if a[1] != b[1]:
        raise ValueError("snapshots differ in stage/start coverage; matched counterfactual is undefined")
    shared=sorted(set(a[0])&set(b[0]))
    if not shared:
        raise ValueError("no common models for the selected phase")
    cells = {}
    ranks = {}
    for date,data in (("old",a),("new",b)):
        for method in METHODS:
            s=ranking(data,method,shared)
            full=ranking(data,method,data[0])
            ranks[date,method]=s
            cells[f"{date}_{method}"]={"matched_winners":winners(s),"full_winners":winners(full)}
    compare=compare_order_counts if counts_only else compare_order
    effects={
        "formula_with_old_rows":compare(ranks["old","harmonic"],ranks["old","arithmetic"]),
        "formula_with_new_rows":compare(ranks["new","harmonic"],ranks["new","arithmetic"]),
        "rows_under_harmonic":compare(ranks["old","harmonic"],ranks["new","harmonic"]),
        "rows_under_arithmetic":compare(ranks["old","arithmetic"],ranks["new","arithmetic"]),
    }
    summary = dict(
        rows={"old":len(old),"new":len(new),"shared":len(shared_keys),"unchanged":len(shared_keys)-len(changed),
              "changed":len(changed),"score_changes":len(score_changes),"start_changes":len(start_changes),
              "added":len(set(new)-set(old)),"removed":len(set(old)-set(new))},
        phase=phase,stages=list(a[1]),shared_roster=shared,added_models=sorted(set(b[0])-set(a[0])),
        removed_models=sorted(set(a[0])-set(b[0])),counterfactuals=cells,contrasts=effects)
    if counts_only:
        summary["contrast_mode"]="counts-only"
    designs=a[1]
    if with_omissions and all(len(v)>1 for v in designs.values()):
        summary["matched_omissions"] = _omission_support(a,effects["formula_with_old_rows"]["reversals"])
    else:
        summary["matched_omissions"]=None
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("old")
    p.add_argument("new")
    p.add_argument("--phase",default="blind")
    p.add_argument("--no-omissions",action="store_true")
    p.add_argument("--counts-only",action="store_true",help="count pair reversals and ties without enumerating pair identities or omissions")
    a=p.parse_args()
    try:
        with open(a.old,encoding="utf-8-sig",newline="") as f, open(a.new,encoding="utf-8-sig",newline="") as g:
            r=assess(load_rows(f),load_rows(g),a.phase,not (a.no_omissions or a.counts_only),a.counts_only)
    except (OSError,ValueError,UnicodeError,csv.Error) as e:
        p.exit(2,"cannot compare: "+str(e)+"\n")
    print(json.dumps(r,sort_keys=True,indent=2))


if __name__ == "__main__":
    main()

