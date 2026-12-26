"""Exact precision@k bounds over all reorderings of equal declared scores."""
import argparse
from fractions import Fraction
import json
from pathlib import Path


def unique(pairs):
    obj = {}
    for k, v in pairs:
        if k in obj:
            raise ValueError("duplicate JSON property")
        obj[k] = v
    return obj


def assess(rows, k):
    if not isinstance(rows, list) or not 1 <= len(rows) <= 100000:
        raise ValueError("expected 1 to 100000 complete roster rows")
    if type(k) is not int or not 1 <= k <= len(rows):
        raise ValueError("k must be an integer within the roster")
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {"id", "score", "relevant"}:
            raise ValueError("expected id, integer score, and Boolean relevant")
        if not isinstance(row["id"], str) or not row["id"].strip() or row["id"] in seen:
            raise ValueError("expected distinct nonempty row ids")
        seen.add(row["id"])
        if type(row["score"]) is not int or type(row["relevant"]) is not bool:
            raise ValueError("expected integer score and Boolean relevant")
    cutoff = sorted((row["score"] for row in rows), reverse=True)[k-1]
    above = [r for r in rows if r["score"] > cutoff]
    tied = [r for r in rows if r["score"] == cutoff]
    found = sum(r["relevant"] for r in above)
    positives = sum(r["relevant"] for r in tied)
    slots = k-len(above)
    low = found+max(0, slots-(len(tied)-positives))
    high = found+min(slots, positives)
    return {"rows": len(rows), "k": k, "cutoff_score": cutoff,
            "above": len(above), "above_relevant": found, "boundary": len(tied),
            "boundary_relevant": positives, "boundary_slots": slots,
            "relevant_count_bounds": [low, high],
            "precision_bounds": [str(Fraction(low,k)), str(Fraction(high,k))],
            "tie_order_changes_precision": low != high}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("rows", type=Path)
    p.add_argument("--k", type=int, required=True)
    a = p.parse_args()
    try:
        if a.rows.stat().st_size > 8*1024*1024:
            raise ValueError("input exceeds 8 MiB")
        result = assess(json.loads(a.rows.read_text(encoding="utf-8"), object_pairs_hook=unique), a.k)
    except (ValueError, OSError, RecursionError) as e:
        p.error(str(e))
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
