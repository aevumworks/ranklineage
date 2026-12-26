"""Compare exact pooled and equal-fold binary F1 from shared confusion counts."""
import argparse
from fractions import Fraction
import json
from pathlib import Path

from rankdiff import compare_order, winners


def score(positive, tp, fp):
    denominator = positive + tp + fp
    return Fraction(2 * tp, denominator) if denominator else Fraction(0)


def count(value):
    return type(value) is int and 0 <= value <= 10**9


def assess(folds):
    if not isinstance(folds, list) or not 1 <= len(folds) <= 1000:
        raise ValueError("provide 1–1000 disjoint declared folds")
    roster = None
    total_pos = 0
    pooled = {}
    per_fold = {}
    names = set()
    for fold in folds:
        if not isinstance(fold, dict) or set(fold) != {"id", "positive", "negative", "models"}:
            raise ValueError("invalid fold fields")
        name, pos, neg, models = (fold[k] for k in ("id", "positive", "negative", "models"))
        if (not isinstance(name, str) or not name.strip() or name in names or
                not count(pos) or not count(neg) or pos + neg == 0 or
                not isinstance(models, dict) or not 1 <= len(models) <= 100 or
                any(not isinstance(k, str) or not k.strip() for k in models)):
            raise ValueError("invalid or repeated fold")
        names.add(name)
        if roster is None:
            roster = set(models)
            pooled = {m: [0, 0] for m in roster}
            per_fold = {m: [] for m in roster}
        if set(models) != roster:
            raise ValueError("all folds must have identical model roster")
        total_pos += pos
        for m, counts in models.items():
            if (not isinstance(counts, dict) or set(counts) != {"tp", "fp"} or
                    not count(counts["tp"]) or not count(counts["fp"]) or
                    counts["tp"] > pos or counts["fp"] > neg):
                raise ValueError("invalid confusion counts")
            tp, fp = counts["tp"], counts["fp"]
            pooled[m][0] += tp
            pooled[m][1] += fp
            per_fold[m].append(score(pos, tp, fp))
    a = {m: score(total_pos, *pooled[m]) for m in sorted(roster)}
    b = {m: sum(per_fold[m]) / len(folds) for m in sorted(roster)}
    return {"pooled": {m: str(v) for m, v in a.items()},
            "equal_fold": {m: str(v) for m, v in b.items()},
            "pooled_winners": winners(a), "equal_fold_winners": winners(b),
            **compare_order(a, b)}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("input", type=Path)
    args = p.parse_args()
    try:
        with args.input.open("rb") as f:
            raw = f.read(2_000_001)
        if len(raw) > 2_000_000:
            raise ValueError("input exceeds 2 MB")
        def unique(pairs):
            d = {}
            for k, v in pairs:
                if k in d:
                    raise ValueError("duplicate JSON member")
                d[k] = v
            return d
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        result = assess(data)
    except (ValueError, OSError, UnicodeError, RecursionError) as e:
        p.error(str(e))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
