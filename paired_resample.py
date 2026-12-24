"""Exact paired empirical start-resampling sensitivity for unchanged shared scores."""
import argparse
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement, product
import json
from math import comb, factorial, prod
from pathlib import Path

from rankdiff import aggregate, grid, load_rows, METHODS, winners


def multinomial(values):
    return factorial(len(values)) // prod(factorial(n) for n in Counter(values).values())


def assess_resamples(old_rows, new_rows, phase="blind"):
    old_models, design, old = grid(old_rows, phase)
    new_models, new_design, new = grid(new_rows, phase)
    if design != new_design:
        raise ValueError("stage/start design differs")
    shared = sorted(set(old_models) & set(new_models))
    if not shared:
        raise ValueError("no shared models")
    if any(old[m,s] != new[m,s] for m in shared for s in design):
        raise ValueError("shared scores changed; this formula-only experiment is not applicable")
    # Explicit small-grid work budget, not a Monte Carlo approximation.
    sizes = [len(starts) for starts in design.values()]
    if any(n > 12 for n in sizes):
        raise ValueError("start grid exceeds exact resampling limit")
    distinct = prod(comb(2*n-1,n) for n in sizes)
    if distinct > 10_000 or distinct * len(new_models) * len(design) > 1_000_000:
        raise ValueError("exact resampling work budget exceeded")
    total_expected = prod(n**n for n in sizes)
    stage_choices = []
    for s, starts in design.items():
        choices = []
        n = len(starts)
        for selection in combinations_with_replacement(starts,n):
            weight = multinomial(selection)
            means = {m: sum(new[m,s][i] for i in selection) / n for m in new_models}
            choices.append((weight,means))
        stage_choices.append(choices)
    counts = {f"{method}_{kind}": Counter() for method in METHODS for kind in ("fixed","all")}
    changed_winners = {"fixed":0,"all":0}
    total=0
    for items in product(*stage_choices):
        weight = prod(x[0] for x in items)
        total += weight
        means = [x[1] for x in items]
        sets={}
        for method in METHODS:
            scores = {m: aggregate([v[m] for v in means],method) for m in new_models}
            for kind, roster in (("fixed",shared),("all",new_models)):
                win=tuple(winners({m:scores[m] for m in roster}))
                counts[f"{method}_{kind}"][win]+=weight
                sets[method,kind]=win
        for kind in changed_winners:
            changed_winners[kind]+=weight*(sets["harmonic",kind]!=sets["arithmetic",kind])
    if total != total_expected or any(sum(c.values()) != total for c in counts.values()):
        raise ValueError("resampling weight mismatch")
    return {"phase":phase,"shared_models":len(shared),"all_models":len(new_models),
            "starts_per_stage":dict(zip(design,sizes)),
            "weighted_multisets":distinct,"ordered_resamples":total,
            "winner_sets":{key:[{"models":list(ms),"count":n}
                                 for ms,n in sorted(c.items(),key=lambda item: (-item[1],item[0]))]
                            for key,c in counts.items()},
            "formula_winner_set_differs":changed_winners}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("old",type=Path)
    p.add_argument("new",type=Path)
    p.add_argument("--phase",default="blind")
    a=p.parse_args()
    try:
        with a.old.open(encoding="utf-8",newline="") as f:
            old=load_rows(f)
        with a.new.open(encoding="utf-8",newline="") as f:
            new=load_rows(f)
        result=assess_resamples(old,new,a.phase)
    except (OSError,ValueError) as exc:
        p.exit(2,f"Cannot resample: {exc}\n")
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
