"""Compare aggregate resolved-ID membership in two explicit result reports."""
import argparse
from fractions import Fraction
import itertools
import json
from pathlib import Path
import sys

FIELDS = ("resolved", "no_generation", "no_logs")


def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("duplicate JSON key")
        obj[key] = value
    return obj


def groups(obj):
    if not isinstance(obj, dict) or set(obj) != set(FIELDS):
        raise ValueError("expected the three declared result lists")
    result = {}
    for field in FIELDS:
        items = obj[field]
        if (not isinstance(items, list) or any(not isinstance(x, str) or not x.strip() for x in items)
                or len(set(items)) != len(items)):
            raise ValueError("result lists must have unique nonblank string IDs")
        result[field] = set(items)
    if any(a & b for a, b in itertools.combinations(result.values(), 2)):
        raise ValueError("result categories intersect")
    return result


def read_report(path):
    with Path(path).open("rb") as f:
        raw = f.read(1_048_577)
    if len(raw) > 1_048_576:
        raise ValueError("report exceeds byte budget")
    return json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)


def compare(left, right):
    a, b = groups(left), groups(right)
    x, y = a["resolved"], b["resolved"]
    union = x | y
    return {"left": {k: len(v) for k, v in a.items()},
            "right": {k: len(v) for k, v in b.items()},
            "both_resolved": len(x & y), "left_only_resolved": len(x - y),
            "right_only_resolved": len(y - x),
            "resolved_membership_difference": len(x ^ y),
            "resolved_union_count": len(union),
            "jaccard": str(Fraction(len(x & y), len(union))) if union else None}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("left", type=Path)
    p.add_argument("right", type=Path)
    args = p.parse_args(argv)
    try:
        print(json.dumps(compare(read_report(args.left), read_report(args.right)), sort_keys=True))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"comparison unavailable: {type(exc).__name__}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
