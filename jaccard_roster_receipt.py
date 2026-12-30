"""Exact unweighted multilabel IoU with independently pinned scope and policy."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

MAX_BYTES = 4 * 1024 * 1024


def unique(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate member")
        out[key] = value
    return out


def load(path, pin=None):
    with Path(path).open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES or (pin is not None and hashlib.sha256(raw).hexdigest() != pin):
        raise ValueError("invalid input size or approved digest")
    return json.loads(raw.decode("utf8"), object_pairs_hook=unique)


def names(values, limit, minimum=1):
    if (not isinstance(values, list) or not minimum <= len(values) <= limit
            or any(not isinstance(x, str) or not 1 <= len(x) <= 128 for x in values)
            or len(set(values)) != len(values)):
        raise ValueError("unique literal names required")
    return set(values)


def rows(doc, labels):
    if not isinstance(doc, list) or not 1 <= len(doc) <= 4096:
        raise ValueError("bounded row roster required")
    result = {}
    for row in doc:
        if not isinstance(row, dict) or set(row) != {"id", "labels"}:
            raise ValueError("invalid row")
        ident = row["id"]
        names([ident], 1)
        selected = names(row["labels"], 256, 0)
        if ident in result or not selected <= labels:
            raise ValueError("duplicate row or unknown label")
        result[ident] = selected
    return result


def exact(truth, pred):
    n=len(truth)
    if not n:raise ValueError("nonempty truth roster required")
    intersection=union=empty=0
    numerators={}
    for k,v in truth.items():
        p=pred[k]
        i=len(v & p)
        u=len(v)+len(p)-i
        intersection+=i
        union+=u
        if u:
            # Exact linearity: sum i/u for a shared denominator once.
            # No per-row Fraction or materialized union is required.
            numerators[u]=numerators.get(u,0)+i
        else:empty+=1
    nonempty=sum((Fraction(i,u) for u,i in numerators.items()),Fraction())
    return {
        "micro:0": Fraction(intersection, union) if union else Fraction(0),
        "micro:1": Fraction(intersection, union) if union else Fraction(1),
        "samples:0": nonempty / n,
        "samples:1": (nonempty + empty) / n,
    }, {"rows": n, "empty_union_rows": empty, "intersections": intersection, "unions": union}


def analyze(plan, observations):
    if not isinstance(plan, dict) or set(plan) != {"labels", "truth", "models", "average", "zero_division"}:
        raise ValueError("explicit scope and policy required")
    labels = names(plan["labels"], 256, 2)
    expected = names(plan["models"], 32)
    if plan["average"] not in ("micro", "samples") or type(plan["zero_division"]) is not int or plan["zero_division"] not in (0, 1):
        raise ValueError("unsupported averaging policy")
    truth = rows(plan["truth"], labels)
    if not isinstance(observations, list) or len(observations) > 32:
        raise ValueError("invalid observations")
    models = {}
    for item in observations:
        if not isinstance(item, dict) or set(item) != {"model", "rows"}:
            raise ValueError("invalid model")
        model = item["model"]
        names([model], 1)
        if model in models:
            raise ValueError("duplicate model")
        models[model] = rows(item["rows"], labels)
    # Never score a partial model roster or silently drop unevaluated images.
    missing = sorted(expected - models.keys())
    extra = sorted(models.keys() - expected)
    bad_rows = {k: {"missing": sorted(truth.keys() - v.keys()), "extra": sorted(v.keys() - truth.keys())}
                for k, v in models.items() if v.keys() != truth.keys()}
    if missing or extra or bad_rows:
        return {"complete": False, "missing_models": missing, "extra_models": extra,
                "row_roster_mismatches": bad_rows, "winners": None}
    scores = {}
    counts = {}
    for model, pred in models.items():
        scores[model], counts[model] = exact(truth, pred)
    winners = {policy: sorted(k for k, score in scores.items() if score[policy] == max(x[policy] for x in scores.values()))
               for policy in next(iter(scores.values()))}
    selected = f"{plan['average']}:{plan['zero_division']}"
    return {"complete": True, "selected_policy": selected, "winners": winners[selected],
            "policy_winners": winners, "counts": counts,
            "scores": {k: {p: str(v) for p, v in s.items()} for k, s in scores.items()}}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan"); p.add_argument("observations")
    p.add_argument("--require-plan-sha256", required=True)
    a = p.parse_args()
    try:
        result = analyze(load(a.plan, a.require_plan_sha256), load(a.observations))
    except (OSError, ValueError, TypeError, RecursionError):
        p.exit(2, "review unavailable: invalid plan or evidence\n")
    print(json.dumps(result, sort_keys=True))
    return int(not result["complete"])


if __name__ == "__main__":
    raise SystemExit(main())
