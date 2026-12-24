"""Conservative order bounds for pinned one-decimal LexGLUE scores.

Assumes independent closed half-tenth intervals, not observed unrounded
scores or sampling uncertainty. Lower and upper aggregate bounds are exact.
"""
import argparse
from fractions import Fraction as F
from itertools import combinations
import json
from math import prod
from pathlib import Path

from lexglue_report import MODELS, TASKS, read_pinned


def aggregate(values, method):
    if not values:
        raise ValueError("nonempty score vector required")
    if method == "arithmetic":
        return sum(values) / len(values)
    if method == "harmonic":
        return F(0) if not all(values) else len(values) / sum(1 / v for v in values)
    if method == "geometric":
        # Equal-length nonnegative products preserve geometric mean order.
        return prod(values)
    raise ValueError("unknown aggregation")


def bounds(values, method):
    x = [F(v) for v in values]
    if any(not 0 <= v <= 100 for v in x):
        raise ValueError("score outside percentage range")
    half = F(1,20)
    return (aggregate([max(F(0),v-half) for v in x], method),
            aggregate([min(F(100),v+half) for v in x], method))


def relations(intervals):
    result = {}
    for a,b in combinations(sorted(intervals),2):
        lo_a, hi_a = intervals[a]
        lo_b, hi_b = intervals[b]
        result[(a,b)] = 1 if lo_a > hi_b else -1 if lo_b > hi_a else 0
    return result


def report(intervals):
    signs = relations(intervals)
    return {"strict_pairs": sum(v != 0 for v in signs.values()),
            "non_strict_pairs": [list(pair) for pair, v in signs.items() if not v],
            "possible_winners": [a for a in sorted(intervals)
                                 if all(intervals[a][1] >= intervals[b][0] for b in intervals)],
            "guaranteed_unique_winners": [a for a in sorted(intervals)
                                          if all(a == b or intervals[a][0] > intervals[b][1]
                                                 for b in intervals)]}


def audit(before, corrected):
    output = {}
    for name, tasks, method in [
        ("SCOTUS", ("SCOTUS",), "arithmetic"),
        ("EUR-LEX", ("EUR-LEX",), "arithmetic"),
        *((f"all_{m}", TASKS, m) for m in ("arithmetic","harmonic","geometric")),
    ]:
        intervals = [{a: bounds([table[a][t] for t in tasks],method) for a in MODELS}
                     for table in (before,corrected)]
        signs = [relations(v) for v in intervals]
        output[name] = {"before":report(intervals[0]),"corrected":report(intervals[1]),
                        "guaranteed_strict_reversals":sum(signs[0][p]*signs[1][p] == -1
                                                         for p in signs[0])}
    return {"assumption":"independent closed +/- 0.05 percentage-point intervals, clipped to 0..100",
            "cohort":list(MODELS),"comparisons":output}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("before",type=Path)
    p.add_argument("corrected",type=Path)
    a=p.parse_args()
    try:
        print(json.dumps(audit(read_pinned(a.before,"before"),read_pinned(a.corrected,"corrected")),
                         indent=2,sort_keys=True))
    except (OSError,ValueError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
