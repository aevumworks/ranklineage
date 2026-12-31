"""Audit a flat partition of an approved full merge tree at a strict threshold.

Every retained merge and all its descendants must be strictly below the
threshold. This checks the cut, not the estimator's tree-building algorithm.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from nullable_topk_receipt import _read

MAX_LEAVES = 100000


def binary64(token):
    if type(token) is not str or len(token) > 32:
        raise ValueError("canonical binary64 hex required")
    value = float.fromhex(token)
    if not math.isfinite(value) or value < 0 or value.hex() != token:
        raise ValueError("finite nonnegative canonical binary64")
    return value


def expected(plan):
    if type(plan) is not dict or set(plan) != {"leaf_ids", "merges", "threshold_hex"}:
        raise ValueError("approved full tree and threshold required")
    ids, merges = plan["leaf_ids"], plan["merges"]
    if (type(ids) is not list or not 1 <= len(ids) <= MAX_LEAVES
            or any(type(x) is not str or not 1 <= len(x) <= 256 for x in ids)
            or len(set(ids)) != len(ids) or type(merges) is not list
            or len(merges) != len(ids)-1):
        raise ValueError("full binary tree and distinct leaf IDs required")
    threshold = binary64(plan["threshold_hex"])
    n = len(ids)
    active = set(range(n))
    allowed = [True] * n
    children = []
    for node, merge in enumerate(merges, n):
        if type(merge) is not dict or set(merge) != {"children","distance_hex"}:
            raise ValueError("merge shape")
        pair = merge["children"]
        if (type(pair) is not list or len(pair) != 2
                or any(type(x) is not int for x in pair)
                or pair[0] == pair[1] or any(x not in active for x in pair)):
            raise ValueError("merge must consume two active subtrees")
        a,b = pair
        active.remove(a)
        active.remove(b)
        active.add(node)
        allowed.append(binary64(merge["distance_hex"]) < threshold and allowed[a] and allowed[b])
        children.append((a,b))
    if active != {2*n-2}:
        raise ValueError("tree not fully connected")
    # Visit each node once; avoid recursive depth or per-merge member copies.
    groups = []
    stack = [2*n-2]
    while stack:
        root = stack.pop()
        if not allowed[root]:
            stack.extend(children[root-n])
            continue
        group = []
        todo = [root]
        while todo:
            node = todo.pop()
            if node < n:
                group.append(ids[node])
            else:
                todo.extend(children[node-n])
        groups.append(sorted(group))
    return sorted(groups)


def review(plan, observed):
    wanted = expected(plan)
    ids = set(plan["leaf_ids"])
    if type(observed) is not list or len(observed) > MAX_LEAVES:
        raise ValueError("observed cluster groups required")
    seen, groups = set(), []
    for group in observed:
        if type(group) is not list or not 1 <= len(group) <= MAX_LEAVES:
            raise ValueError("nonempty group")
        for leaf in group:
            if type(leaf) is not str or not 1 <= len(leaf) <= 256 or leaf in seen:
                raise ValueError("every observed ID must be unique")
            seen.add(leaf)
            if len(seen) > MAX_LEAVES:
                raise ValueError("member budget")
        groups.append(sorted(group))
    actual = sorted(groups)
    return {"matched": actual == wanted, "expected_clusters": len(wanted),
            "observed_clusters": len(actual), "missing_ids": sorted(ids-seen),
            "unexpected_ids": sorted(seen-ids),
            "unmatched_expected_groups": len(set(map(tuple,wanted))-set(map(tuple,actual))),
            "unmatched_observed_groups": len(set(map(tuple,actual))-set(map(tuple,wanted)))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("observed", type=Path)
    p.add_argument("--plan-sha256", required=True)
    a = p.parse_args()
    try:
        raw, plan = _read(a.plan)
        if hashlib.sha256(raw).hexdigest() != a.plan_sha256:
            raise ValueError("approved plan digest mismatch")
        _, observed = _read(a.observed)
        r = review(plan, observed)
    except (ValueError, TypeError, OSError, OverflowError, RecursionError, UnicodeError):
        p.exit(2, "threshold tree evidence unavailable\n")
    print(json.dumps(r, sort_keys=True))
    return int(not r["matched"])


if __name__ == "__main__":
    raise SystemExit(main())
