"""Disjoint order-change signatures for a fixed-roster 2×2 rank experiment."""
from collections import Counter
from itertools import combinations

def pair_signatures(a,b,c,d):
    """Order cells as old data/old rule, old/new, new/old, new/new.

    Individual edge counts overlap. This table assigns each pair to one
    four-sign state, preserving ties before deriving any change category.
    Mappings are consistent in score direction (lower or higher).
    """
    if not set(a)==set(b)==set(c)==set(d):
        raise ValueError("pair signatures require one identical roster across all four cells")
    pairs=Counter()
    for x,y in combinations(sorted(a),2):
        signs=""
        for scores in (a,b,c,d):
            signs += "=" if scores[x]==scores[y] else "<" if scores[x]<scores[y] else ">"
        pairs[signs]+=1
    return dict(sorted(pairs.items()))

def summarize(signatures):
    """Nonadditive classification. A 'both' pair is not two distinct pairs."""
    count=Counter()
    for state,n in signatures.items():
        a,b,c,d=state
        formula=(a!=b or c!=d)
        data=(a!=c or b!=d)
        label="both_axes" if formula and data else "formula_only" if formula else "data_only" if data else "unchanged"
        count[label]+=n
    return {k:count[k] for k in ("unchanged","formula_only","data_only","both_axes")}
