"""Exact multioutput R² under explicitly selected scope and constant policy."""
import argparse
from fractions import Fraction as F
import json
from jaccard_roster_receipt import load, names

POLICIES = ("uniform_finite", "variance_finite", "strict_uniform")


def rows(doc, columns):
    if not isinstance(doc, list) or not 2 <= len(doc) <= 4096:
        raise ValueError("bounded row roster required")
    result = {}
    for row in doc:
        if not isinstance(row, dict) or set(row) != {"id", "values"}:
            raise ValueError("row declaration")
        key, vals = row["id"], row["values"]
        names([key], 1)
        if key in result or not isinstance(vals, dict) or vals.keys() != columns:
            raise ValueError("duplicate row or wrong output roster")
        if any(type(v) is not int or abs(v) > 10**9 for v in vals.values()):
            raise ValueError("bounded exact integer values required")
        result[key] = vals
    return result


def truth_moments(truth, columns):
    """Integer sufficient statistics; no floating cancellation or per-row fractions."""
    n = len(truth)
    result = {}
    for col in sorted(columns):
        total = square = 0
        for row in truth.values():
            value = row[col]
            total += value
            square += value * value
        result[col] = F(n * square - total * total, n)
    return result


def exact(truth, pred, columns):
    return _exact_with_moments(truth, pred, columns, truth_moments(truth, columns))


def _exact_with_moments(truth, pred, columns, sst):
    sse, finite, raw = {}, {}, {}
    for col in sorted(columns):
        sse[col] = sum((truth[k][col]-pred[k][col])**2 for k in truth)
        if sst[col]:
            raw[col] = finite[col] = 1-F(sse[col], sst[col])
        else:
            raw[col] = "undefined_perfect" if sse[col] == 0 else "negative_infinity"
            finite[col] = F(int(sse[col] == 0))
    uniform = sum(finite.values())/len(columns)
    weight = sum(sst.values())
    return {"uniform_finite":uniform,
            "variance_finite":sum(finite[k]*sst[k] for k in columns)/weight if weight else None,
            "strict_uniform":uniform if all(sst.values()) else None}, {
              k:dict(sse=str(sse[k]), sst=str(sst[k]), raw=str(raw[k]),
                     finite=str(finite[k])) for k in sorted(columns)}


def analyze(plan, observations):
    if not isinstance(plan, dict) or set(plan) != {"columns", "truth", "models", "policy"}:
        raise ValueError("explicit plan required")
    columns = names(plan["columns"], 32, 2)
    expected = names(plan["models"], 32)
    if plan["policy"] not in POLICIES:
        raise ValueError("explicit supported policy required")
    truth = rows(plan["truth"], columns)
    if not isinstance(observations, list) or len(observations) > 32:
        raise ValueError("bounded observations")
    models = {}
    for obs in observations:
        if not isinstance(obs, dict) or set(obs) != {"model", "rows"}:
            raise ValueError("model declaration")
        key = obs["model"]
        names([key], 1)
        if key in models:
            raise ValueError("duplicate model")
        models[key] = rows(obs["rows"], columns)
    bad = {k:dict(missing=sorted(truth.keys()-v.keys()), extra=sorted(v.keys()-truth.keys()))
           for k,v in models.items() if truth.keys() != v.keys()}
    if models.keys() != expected or bad:
        return dict(complete=False, winners=None, missing_models=sorted(expected-models.keys()),
                    extra_models=sorted(models.keys()-expected), row_roster_mismatches=bad)
    scores, counts = {}, {}
    moments = truth_moments(truth, columns)
    for key,pred in models.items():
        scores[key],counts[key] = _exact_with_moments(truth,pred,columns,moments)
    winners = {}
    for policy in POLICIES:
        vals = {k:s[policy] for k,s in scores.items()}
        winners[policy] = None if any(v is None for v in vals.values()) else sorted(
            k for k,v in vals.items() if v == max(vals.values()))
    return dict(complete=True, selected_policy=plan["policy"], winners=winners[plan["policy"]],
                policy_winners=winners, per_output=counts,
                scores={k:{p:None if v is None else str(v) for p,v in s.items()}
                        for k,s in scores.items()})


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan"); p.add_argument("observations")
    p.add_argument("--require-plan-sha256",required=True)
    a=p.parse_args()
    try:r=analyze(load(a.plan,a.require_plan_sha256),load(a.observations))
    except (OSError,ValueError,TypeError,RecursionError):p.exit(2,"R2 evidence unavailable\n")
    print(json.dumps(r,sort_keys=True))
    return 0 if r["complete"] and r["winners"] is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
