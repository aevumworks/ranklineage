"""Independent one-sided Clopper-Pearson endpoint receipt, stdlib only."""
import argparse
from fractions import Fraction
import hashlib
import json
from math import comb, isfinite
from pathlib import Path

GRID = 1 << 50
TOLERANCE = 2e-12


def endpoint(k, n, alpha, side):
    """Return a dyadic enclosure, using exact integer binomial tails."""
    if type(k) is not int or type(n) is not int or not 1 <= n <= 200 or not 0 <= k <= n:
        raise ValueError("require integer 0 <= count <= n <= 200")
    alpha = Fraction(str(alpha))
    if not 0 < alpha < 1 or side not in ("larger", "smaller"):
        raise ValueError("require 0 < alpha < 1 and a one-sided alternative")
    if side == "larger" and k == 0:
        return 0.0, 0.0
    if side == "smaller" and k == n:
        return 1.0, 1.0
    # By symmetry both problems reduce to an increasing upper binomial tail.
    count = k if side == "larger" else n - k
    weights = [(i, comb(n, i)) for i in range(count, n + 1)]
    target = alpha.numerator * GRID ** n
    lo, hi = 0, GRID
    while hi - lo > 1:
        p = (lo + hi) // 2
        total = sum(c * p ** i * (GRID - p) ** (n - i) for i, c in weights)
        if total * alpha.denominator < target:
            lo = p
        else:
            hi = p
    if side == "smaller":
        return (GRID - hi) / GRID, (GRID - lo) / GRID
    return lo / GRID, hi / GRID


def receipt(k, n, alpha, side, bounds):
    lo, hi = endpoint(k, n, alpha, side)
    if not isinstance(bounds, list) or len(bounds) != 2 or any(
        type(x) not in (int, float) or not isfinite(x) for x in bounds
    ):
        raise ValueError("require two finite numeric bounds")
    a, b = bounds
    fixed, moving = (b, a) if side == "larger" else (a, b)
    correct_fixed = 1 if side == "larger" else 0
    valid = 0 <= a <= b <= 1 and fixed == correct_fixed and lo-TOLERANCE <= moving <= hi+TOLERANCE
    return {"accepted": valid, "alternative": side, "endpoint_enclosure": [lo, hi],
            "fixed_endpoint": correct_fixed}


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("observed", type=Path)
    parser.add_argument("--plan-sha256", required=True)
    args = parser.parse_args()
    raw = args.plan.read_bytes()
    if hashlib.sha256(raw).hexdigest() != args.plan_sha256:
        parser.error("plan digest mismatch")
    plan = json.loads(raw, object_pairs_hook=unique_pairs)
    observed = json.loads(args.observed.read_bytes(), object_pairs_hook=unique_pairs)
    if not isinstance(plan, dict) or not isinstance(observed, dict) or not plan or plan.keys() != observed.keys():
        parser.error("case roster mismatch")
    results = {}
    for name, case in plan.items():
        if case["method"] != "beta":
            parser.error("only exact beta intervals supported")
        results[name] = receipt(case["count"], case["nobs"], case["alpha"],
                                case["alternative"], observed[name])
    print(json.dumps(results, indent=2, sort_keys=True))
    return 0 if all(r["accepted"] for r in results.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
