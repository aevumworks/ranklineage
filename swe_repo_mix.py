"""Audit a pinned SWE-bench Verified top-ten roster under repository weights.

Use locally obtained public result records only. This is a descriptive
sensitivity experiment, not a model evaluation or a significance test.
"""
import argparse
from collections import Counter
from fractions import Fraction as Q
import itertools
import json
from pathlib import Path
import re
import sys

from resolved_overlap import groups, unique_object

FOLDER = re.compile(r"[A-Za-z0-9_.+-]+")
INSTANCE = re.compile(r"([A-Za-z0-9_.-]+)__([A-Za-z0-9_.-]+)-[0-9]+")
FOCUS = "django/django"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path, limit):
    with Path(path).open("rb") as f:
        raw = f.read(limit + 1)
    require(len(raw) <= limit, "input exceeds byte budget")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object,
                      parse_float=Q)


def repo_of(instance):
    require(isinstance(instance, str), "invalid instance ID")
    m = INSTANCE.fullmatch(instance)
    require(m is not None, "invalid instance ID")
    return "/".join(m.groups())


def select_roster(board):
    verified = [x for x in board["leaderboards"] if x["name"] == "Verified"]
    require(len(verified) == 1, "expected exactly one Verified board")
    records = verified[0]["results"]
    require(isinstance(records, list) and len(records) >= 10, "expected ten entries")
    selected = []
    seen = set()
    for row in records:
        name, raw = row["folder"], row["resolved"]
        require(isinstance(name, str) and FOLDER.fullmatch(name)
                and name not in (".", "..") and name not in seen, "invalid/repeated folder")
        require(type(raw) in (int, Q) and 0 <= raw <= 100, "invalid score")
        seen.add(name)
        selected.append((name, Q(raw)))
    return sorted(selected, key=lambda v: (-v[1], v[0]))[:10]


def load_records(roster, root):
    universe = None
    explicit = {}
    root = Path(root)
    for name, _ in roster:
        p = root / "evaluation" / "verified" / name / "per_instance_details.json"
        if not p.is_file():
            continue
        detail = read_json(p, 2_000_000)
        require(isinstance(detail, dict) and len(detail) == 500, "invalid universe")
        require(all(isinstance(v, dict) and type(v.get("resolved")) is bool
                    for v in detail.values()), "expected explicit resolved booleans")
        ids = set(detail)
        for i in ids:
            repo_of(i)
        if universe is None:
            universe = ids
        require(ids == universe, "explicit instance universes differ")
        explicit[name] = {i for i, v in detail.items() if v["resolved"]}
    require(universe is not None, "no explicit instance universe supplied")
    denom = dict(Counter(map(repo_of, universe)))
    require(FOCUS in denom and len(denom) > 1, "missing focus or comparison repository")
    observed = {}
    for name, official in roster:
        if name in explicit:
            ids = explicit[name]
        else:
            p = root / "evaluation" / "verified" / name / "results"
            lists = groups(read_json(p / "results.json", 1_048_576))
            require(all(v <= universe for v in lists.values()), "foreign instance ID")
            ids = lists["resolved"]
            breakdown = read_json(p / "resolved_by_repo.json", 100_000)
            counts = Counter(map(repo_of, ids))
            require(set(breakdown) == set(denom), "repository membership differs")
            require(all(type(breakdown[g]["total"]) is int
                        and type(breakdown[g]["resolved"]) is int
                        and breakdown[g]["total"] == denom[g]
                        and breakdown[g]["resolved"] == counts[g] for g in denom),
                    "repository breakdown differs from exact ID counts")
        require(Q(len(ids), 5) == official, "published score differs from recorded IDs")
        observed[name] = ids
    return universe, denom, observed, len(explicit)


def winners(scores):
    best = max(scores.values())
    return sorted(k for k, v in scores.items() if v == best), best


def describe(scores):
    names, best = winners(scores)
    return {"winners": names, "score": str(best)}


def mix_envelope(lines):
    def leader(w):
        return winners({k: (1-w)*a+w*b for k, (a, b) in lines.items()})[0]
    cuts = {Q(0), Q(1)}
    for (_, (a, b)), (_, (c, d)) in itertools.combinations(lines.items(), 2):
        denominator = (b-a)-(d-c)
        if denominator:
            w = (c-a)/denominator
            if 0 < w < 1:
                cuts.add(w)
    cuts = sorted(cuts)
    segments = []
    for left, right in zip(cuts, cuts[1:]):
        win = leader((left+right)/2)
        if segments and segments[-1][2] == win:
            segments[-1] = (segments[-1][0], right, win)
        else:
            segments.append((left, right, win))
    return {"open_intervals":[{"lower": str(a), "upper": str(b), "winners": w}
                              for a,b,w in segments],
            "boundary_winners": [{"weight": str(w), "winners": leader(w)}
                                 for w in [segments[0][0], *(s[1] for s in segments)]]}


def analyze(universe, denom, observed, explicit_count):
    counts = {k: Counter(map(repo_of, ids)) for k,ids in observed.items()}
    total = len(universe)
    baseline = describe({k: Q(len(ids), total) for k,ids in observed.items()})
    macro = describe({k: sum((Q(c[g], denom[g]) for g in denom),Q(0))/len(denom)
                      for k,c in counts.items()})
    omitted = {}
    for g,n in sorted(denom.items()):
        result = describe({k: Q(len(observed[k])-c[g], total-n) for k,c in counts.items()})
        # Independent membership enumeration on the same canonical IDs.
        keep = {i for i in universe if repo_of(i) != g}
        require(result == describe({k: Q(len(ids & keep),len(keep))
                                    for k,ids in observed.items()}), "independent oracle mismatch")
        omitted[g] = result
    n = denom[FOCUS]
    lines = {k: (Q(len(observed[k])-c[FOCUS],total-n), Q(c[FOCUS],n))
             for k,c in counts.items()}
    return {"roster": sorted(observed), "total": total, "groups": denom,
            "explicit_reports": explicit_count, "aggregate_reports":len(observed)-explicit_count,
            "baseline": baseline, "equal_repo_weight": macro, "leave_one_repo_out": omitted,
            "focus_repo": FOCUS, "observed_focus_weight": str(Q(n,total)),
            "focus_weight_regions": mix_envelope(lines)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("leaderboard", type=Path)
    p.add_argument("experiments_root", type=Path)
    args = p.parse_args(argv)
    try:
        roster = select_roster(read_json(args.leaderboard, 32_000_000))
        result = analyze(*load_records(roster,args.experiments_root))
    except (OSError, ValueError, UnicodeError, TypeError, KeyError) as exc:
        print(f"analysis unavailable: {type(exc).__name__}", file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
