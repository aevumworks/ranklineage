"""Exact query-omission sensitivity of a unique geometric-mean leader."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from math import prod

from clickbench import DEFAULT_CATEGORIES, OFFSET, PINS, addition, load


def omission_distance(leader, challenger):
    """Minimum omissions for challenger to beat leader, retaining >=1 query.

    Factors must be exact positive rationals on a common, nonempty grid.
    Returns None if a strict reversal is impossible on any nonempty subset.
    """
    if (not leader or len(leader) != len(challenger)
            or any(type(v) not in (int, Fraction) or v <= 0
                   for v in (*leader, *challenger))):
        raise ValueError("need equal nonempty vectors of positive exact factors")
    ratios = sorted((Fraction(b) / a for a, b in zip(leader, challenger)), reverse=True)
    current = prod(ratios)
    for removed in range(len(ratios)):
        if current < 1:
            return removed
        current /= ratios[removed]
    return None


def margin(factors):
    if len(factors) < 2:
        raise ValueError("need at least two entrants")
    width = len(next(iter(factors.values())))
    if not width or any(len(values) != width or any(
            type(v) not in (int, Fraction) or v <= 0 for v in values)
            for values in factors.values()):
        raise ValueError("need a common nonempty grid of positive exact factors")
    keys = {name: prod(values) for name, values in factors.items()}
    leaders = sorted(name for name, key in keys.items() if key == min(keys.values()))
    if len(leaders) != 1:
        return {"leaders": leaders, "unique_leader": False}
    leader = leaders[0]
    distances = [omission_distance(factors[leader], values)
                 for name, values in factors.items() if name != leader]
    histogram = Counter(d for d in distances if d is not None)
    return {
        "leaders": leaders,
        "unique_leader": True,
        "entrants": len(factors),
        "queries": len(factors[leader]),
        "minimum_omissions_for_strict_overtake": min(histogram, default=None),
        "challenger_counts_by_minimum": dict(sorted(histogram.items())),
        "no_strict_overtake_on_any_nonempty_subset": distances.count(None),
    }


def audit(rows):
    result = {}
    for cohort, subset in (("all_selected_categories", rows),
                           ("default_visible_categories",
                            {k: v for k, v in rows.items() if v.get("category") in DEFAULT_CATEGORIES})):
        for rule, add_startup in (("old", False), ("new", True)):
            factors = {
                name: tuple(OFFSET + q[0] + (addition(item) if add_startup else 0)
                            for q in item["result"])
                for name, item in subset.items()
            }
            result[f"{cohort}_{rule}_rule"] = margin(factors)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("new_snapshot")
    args = parser.parse_args()
    try:
        rows = load(args.new_snapshot, list(PINS)[1])
        result = audit(rows)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
