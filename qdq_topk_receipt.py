"""Separate exact uint8 QDQ TopK conformance from original ranking preservation."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path

MAX_BYTES = 8 * 1024 * 1024
MAX_CASES = 25000
MAX_WIDTH = 1024
MAX_CELLS = 1000000


def integer(value, minimum, maximum):
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError("unsupported integer")
    return value


def ordered_ids(values, ids, k):
    return [ids[i] for i in sorted(range(len(ids)), key=lambda i: (-values[i], i))[:k]]


def expected(scores, ids, k, step):
    integer(step, 1, 2**24)
    if type(scores) is not list or type(ids) is not list or not 1 <= len(ids) <= MAX_WIDTH or len(scores) != len(ids):
        raise ValueError("score and identifier width")
    if any(type(i) is not str or not 1 <= len(i) <= 128 for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("unique literal identifiers required")
    integer(k, 1, len(ids))
    # Common positive scale, zero point 0, exact integer-grid arithmetic;
    # refuse any clipping rather than misclassify saturated comparisons.
    q = [round(Fraction(integer(v, 0, 2**24), step)) for v in scores]
    if any(v > 255 for v in q):
        raise ValueError("saturation outside scope")
    f = ordered_ids(scores, ids, k)
    d = ordered_ids(q, ids, k)
    gap = None
    if k < len(scores):
        values = sorted(scores, reverse=True)
        gap = values[k-1] - values[k]
    return {"codes": q, "float_ids": f, "qdq_ids": d, "cutoff_gap_units": gap,
            "membership_preserved": set(f) == set(d), "order_preserved": f == d}


def review(plan, observed, preservation="none"):
    if preservation not in ("none", "membership", "order"):
        raise ValueError("preservation policy")
    if type(plan) is not dict or set(plan) != {"step_units", "cases"}:
        raise ValueError("plan schema")
    step = integer(plan["step_units"], 1, 2**24)
    cases = plan["cases"]
    if type(cases) is not list or type(observed) is not list or not 1 <= len(cases) <= MAX_CASES or len(cases) != len(observed):
        raise ValueError("case roster")
    fields = ("codes", "float_ids", "qdq_ids")
    result = {"cases": len(cases), "conformance_failures": 0, "membership_changes": 0,
              "order_only_changes": 0, "strict_gap_controls": 0, "strict_gap_membership_changes": 0,
              "equal_step_membership_changes": 0, "first_mismatches": []}
    cells = 0
    for index, (case, actual) in enumerate(zip(cases, observed)):
        if type(case) is not dict or set(case) != {"scores", "ids", "k"}:
            raise ValueError("case schema")
        truth = expected(case["scores"], case["ids"], case["k"], step)
        cells += len(truth["codes"])
        if cells > MAX_CELLS:
            raise ValueError("cell budget")
        if type(actual) is not dict or set(actual) != set(fields):
            raise ValueError("observation schema")
        if type(actual["codes"]) is not list or any(type(v) is not int or not 0 <= v <= 255 for v in actual["codes"]):
            raise ValueError("code type")
        for name in ("float_ids", "qdq_ids"):
            if type(actual[name]) is not list or any(type(v) is not str for v in actual[name]):
                raise ValueError("identifier type")
        changed = [name for name in fields if actual[name] != truth[name]]
        if changed:
            result["conformance_failures"] += 1
            if len(result["first_mismatches"]) < 16:
                result["first_mismatches"].append({"case_index": index, "fields": changed})
        if not truth["membership_preserved"]:
            result["membership_changes"] += 1
            if truth["cutoff_gap_units"] == step:
                result["equal_step_membership_changes"] += 1
        elif not truth["order_preserved"]:
            result["order_only_changes"] += 1
        if truth["cutoff_gap_units"] is not None and truth["cutoff_gap_units"] > step:
            result["strict_gap_controls"] += 1
            result["strict_gap_membership_changes"] += int(not truth["membership_preserved"])
    result["conformant"] = result["conformance_failures"] == 0
    result["membership_preserved"] = result["membership_changes"] == 0
    result["order_preserved"] = result["membership_preserved"] and result["order_only_changes"] == 0
    result["matched"] = result["conformant"] and (preservation == "none" or result[preservation+"_preserved"])
    result["required_preservation"] = preservation
    return result


def unique_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def read(path):
    with path.open("rb") as f:
        raw = f.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise ValueError("input budget")
    return raw


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--require-plan-sha256", required=True)
    p.add_argument("--require-preservation", choices=("none","membership","order"), default="none")
    a = p.parse_args()
    try:
        approved = read(a.plan)
        if hashlib.sha256(approved).hexdigest() != a.require_plan_sha256:
            raise ValueError("unapproved plan")
        got = read(a.observed)
        result = review(json.loads(approved,object_pairs_hook=unique_object),
                        json.loads(got,object_pairs_hook=unique_object),a.require_preservation)
        result["plan_sha256"] = a.require_plan_sha256
        result["observed_sha256"] = hashlib.sha256(got).hexdigest()
    except (ValueError, TypeError, OSError, UnicodeError, RecursionError):
        p.exit(2,"QDQ TopK evidence unavailable\n")
    print(json.dumps(result,sort_keys=True))
    return int(not result["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
