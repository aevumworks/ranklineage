"""Reproduce unique marginal reads for one strict tau²-Bench roster winner."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from replay import (
    COMMIT, MODELS, ORDERS, ROUNDS, alive_tasks, common_tasks, retrieve, stop,
)


def ask_top1(models, tasks, alive, reveal, order):
    lower = dict.fromkeys(models, 0)
    upper = {m: len(alive[m]) for m in models}
    initial = upper.copy()
    if order == "task_interleave":
        queries = ((m, t) for t in tasks for m in models if t in alive[m])
    elif order == "largest_initial_upper_first":
        blocks = sorted(models, key=lambda m: (-initial[m], m))
        queries = ((m, t) for m in blocks for t in tasks if t in alive[m])
    else:
        raise ValueError("unknown reveal order")

    count = 0
    winner = None
    for model, task in queries:
        count += 1
        if reveal(model, task):
            lower[model] += 1
        else:
            upper[model] -= 1
        winner = next((m for m in models if all(
            lower[m] > upper[n] for n in models if n != m)), None)
        if winner is not None:
            break
    if winner is None and any(lower[m] != upper[m] for m in models):
        raise ValueError("exhausted roster replay without a closed score interval")
    return {"unique_reads": count, "winner": winner, "status": "strict-certificate" if winner else "exact-top-tie",
            "lower": lower, "upper": upper}


def exact_winners(scores, roster):
    best = max(scores[m] for m in roster)
    return [m for m in roster if scores[m] == best]


def cache_all_pairs(models, tasks, alive, reveal, order, full):
    cache = {}
    total_logical = 0

    def cached(model, task):
        key = model, task  # cache is freshly scoped to a single domain/heldout
        if key not in cache:
            cache[key] = reveal(model, task)
        return cache[key]

    for pair in combinations(models, 2):
        result = stop(pair, tasks, alive, cached, order)
        expected = exact_winners(full, pair)
        if result["winner"] != (expected[0] if len(expected) == 1 else None):
            raise ValueError("pair replay with shared cache disagrees with full score")
        total_logical += result["reads"]
    return {"unique_reads": len(cache), "logical_reads_without_cache": total_logical}


def scope(models, tasks, panel, heldout):
    if len(models) < 3 or tuple(sorted(set(models))) != tuple(models):
        raise ValueError("expected at least three distinct lexically sorted models")
    alive = alive_tasks(panel, models, tasks, heldout)
    direct = sum(map(len, alive.values()))
    # Independent complete-panel oracle.
    full = {m: sum(all(panel[m][t]) for t in tasks) for m in models}
    expected = exact_winners(full, models)

    runs = {}
    for order in ORDERS:
        seen = set()

        def request_once(model, task):
            key = model, task
            if key in seen:
                # Repeated reveal requests cannot overstate unique policy reads.
                raise ValueError("duplicate model/task lookup in a top-1 replay")
            seen.add(key)
            return panel[model][task][heldout]

        top = ask_top1(models, tasks, alive, request_once, order)
        if top["unique_reads"] != len(seen) or not len(seen) <= direct:
            raise ValueError("unique budget mismatch")
        if top["winner"] != (expected[0] if len(expected) == 1 else None):
            raise ValueError("top-1 decision disagrees with full score")
        if any(not top["lower"][m] <= full[m] <= top["upper"][m] for m in models):
            raise ValueError("bounds excluded the full score")
        pair = cache_all_pairs(models, tasks, alive, lambda m, t: panel[m][t][heldout], order, full)
        if not pair["unique_reads"] <= min(direct, pair["logical_reads_without_cache"]):
            raise ValueError("shared cache exceeded finite read budget")
        runs[order] = {"top1": top, "all_pairs_shared_cache": pair}
    return {"heldout_repetition_zero_based": heldout, "task_denominator": len(tasks),
            "full_passes": full, "full_winners": expected,
            "direct_filtered_unique_reads": direct, "unfiltered_unique_reads": len(tasks) * len(models),
            "policies": runs}


def summarize(rows):
    return {
        "scopes": len(rows),
        "direct_filtered_unique_reads": sum(r["direct_filtered_unique_reads"] for r in rows),
        "unfiltered_unique_reads": sum(r["unfiltered_unique_reads"] for r in rows),
        "orders": {order: {
            "top1_unique_reads": sum(r["policies"][order]["top1"]["unique_reads"] for r in rows),
            "all_pairs_cache_unique_reads": sum(
                r["policies"][order]["all_pairs_shared_cache"]["unique_reads"] for r in rows),
            "all_pairs_uncached_logical_reads": sum(
                r["policies"][order]["all_pairs_shared_cache"]["logical_reads_without_cache"] for r in rows),
        } for order in ORDERS},
    }


def evaluate(data):
    rows = []
    for domain, panel in sorted(data.items()):
        tasks = common_tasks(panel, MODELS)
        for round_index in ROUNDS:
            rows.append({"domain": domain, **scope(MODELS, tasks, panel, round_index)})
    return {
        "source_commit": COMMIT,
        "rows": rows,
        "total": summarize(rows),
        "domains": {d: summarize([r for r in rows if r["domain"] == d]) for d in sorted(data)},
        "strict_winners_confirmed_against_full": sum(len(r["full_winners"]) == 1 for r in rows),
        "top_ties_retained": sum(len(r["full_winners"]) != 1 for r in rows),
        "unit": "Unique logical (domain, model, task, hidden repetition) reveal; other three rounds are known",
    }


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory", type=Path)
    args = cli.parse_args()
    try:
        data, _ = retrieve(args.directory)
        report = evaluate(data)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        cli.exit(2, "cannot replay pinned result inputs: " + type(exc).__name__ + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
