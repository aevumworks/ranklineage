"""Exact paired rank sensitivity when whole groups, not individual rows, are resampled."""
import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path


def assess(groups):
    if not isinstance(groups, list) or not 1 <= len(groups) <= 50:
        raise ValueError("expected 1..50 named groups")
    seen, deltas, rows = set(), [], 0
    for group in groups:
        if not isinstance(group, dict) or set(group) != {"id","rows","a_only","b_only"}:
            raise ValueError("expected named group, rows, and paired discordance counts")
        name = group["id"]
        n, a, b = (group[k] for k in ("rows","a_only","b_only"))
        if not isinstance(name,str) or not name or name in seen:
            raise ValueError("group ids must be nonempty and unique")
        if any(type(x) is not int for x in (n,a,b)) or not 1 <= n or min(a,b)<0 or a+b>n:
            raise ValueError("invalid paired group row counts")
        seen.add(name)
        rows += n
        deltas.append(a-b)
    if rows > 1000:
        raise ValueError("group row total exceeds 1000")
    # A draw repeats or omits whole groups. The denominator (sum of group
    # sizes drawn) is shared by both models, so sign depends on the sum
    # of paired correct-count differences, even for unequal group sizes.
    frequency = Counter(deltas)
    dist = Counter({0:1})
    for _ in groups:
        nxt = Counter()
        for delta,count in dist.items():
            for step,multiplicity in frequency.items():
                nxt[delta+step] += count*multiplicity
        dist = nxt
    total = len(groups)**len(groups)
    counts = {"a_ahead":sum(v for k,v in dist.items() if k>0),
              "tie":dist[0],"b_ahead":sum(v for k,v in dist.items() if k<0)}
    if sum(counts.values()) != total:
        raise AssertionError("resampling count mismatch")
    return {"group_count":len(groups),"original_rows":rows,"original_correct_count_delta":sum(deltas),
            "ordered_group_draws":str(total),"outcome_counts":{k:str(v) for k,v in counts.items()},
            "empirical_percent":{k:round(float(Fraction(v,total)*100),6) for k,v in counts.items()}}


def unique(pairs):
    out={}
    for k,v in pairs:
        if k in out:
            raise ValueError("duplicate JSON member")
        out[k]=v
    return out


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("groups",type=Path)
    args=p.parse_args()
    try:
        with args.groups.open("rb") as f:
            raw=f.read(65537)
        if len(raw)>65536:
            raise ValueError("input exceeds 64 KiB")
        result=assess(json.loads(raw,object_pairs_hook=unique))
    except (OSError,ValueError,RecursionError) as exc:
        p.exit(2,f"Cannot assess: {exc}\n")
    print(json.dumps(result,indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
