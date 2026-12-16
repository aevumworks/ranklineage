"""Offline, pinned tau²-Bench pass-all-four stopping replay; stdlib only."""
import argparse
from collections import defaultdict
from decimal import Decimal
import hashlib
from itertools import combinations
import json
from pathlib import Path

COMMIT = "ac0d50e8897c12788a52b16cf57cc1d148715637"
BASE = "https://raw.githubusercontent.com/sierra-research/tau2-bench/" + COMMIT + "/data/tau2/results/final/"
MODELS = ("claude-3-7-sonnet-20250219", "gpt-4.1-2025-04-14", "o4-mini-2025-04-16")
DOMAINS = {"airline": 50, "retail": 114}
BLOBS = {
    "airline": ("aa5ff43544e0fb3bd49ce682ba9c0d7bad10e74a",
                "f4847076cbf6e509098d22fbf26ff26a7f2b4603",
                "83f3a42988689f8dd1c02c2b4dd7119b2af438a8"),
    "retail": ("1b0e345db5bd9ae5cecfc70ff399f590be70c4f8",
               "b30d695834f16ddbb114e254e9fc35376d819f6b",
               "bfd1be3546169e95d47f49c8b6fdf59e93a20188"),
}
ROUNDS = range(4)
ORDERS = ("task_interleave", "largest_initial_upper_first")


def source_rows():
    for domain, expected_size in DOMAINS.items():
        for model, blob in zip(MODELS, BLOBS[domain]):
            filename = f"{model}_{domain}_default_gpt-4.1-2025-04-14_4trials.json"
            yield domain, model, expected_size, filename, blob


def strict_success(reward):
    if type(reward) is int:
        reward = Decimal(reward)
    if type(reward) is not Decimal or not reward.is_finite():
        raise ValueError("expected a finite numeric reward")
    if not 0 <= reward <= 1:
        raise ValueError("reward out of 0–1 range")
    return reward == 1


def parse_panel(source, expected_size):
    if source["info"]["num_trials"] != 4:
        raise ValueError("expected four-repetition metadata")
    original = [t["id"] for t in source["tasks"]]
    if len(original) != expected_size or len(set(original)) != expected_size:
        raise ValueError("unexpected or repeated task in task listing")
    reward_matrix = defaultdict(dict)
    for sim in source["simulations"]:
        task, trial = sim["task_id"], sim["trial"]
        if not isinstance(task, str) or not task or type(trial) is not int or trial not in ROUNDS:
            raise ValueError("invalid task or repetition identifier")
        if trial in reward_matrix[task]:
            raise ValueError("duplicate task/repetition record")
        reward_matrix[task][trial] = strict_success(sim["reward_info"]["reward"])
    if set(reward_matrix) != set(original) or any(set(v) != set(ROUNDS) for v in reward_matrix.values()):
        raise ValueError("incomplete four-repetition panel or task mismatch")
    return {task: tuple(trials[i] for i in ROUNDS) for task, trials in reward_matrix.items()}


def retrieve(directory):
    data, pins = defaultdict(dict), {}
    for domain, model, expected_size, filename, blob in source_rows():
        raw = (directory / filename).read_bytes()
        obj = hashlib.sha1(usedforsecurity=False)
        obj.update(f"blob {len(raw)}\0".encode("ascii"))
        obj.update(raw)
        if obj.hexdigest() != blob:
            raise ValueError(f"pinned Git blob mismatch: {filename}")
        data[domain][model] = parse_panel(json.loads(raw, parse_float=Decimal), expected_size)
        pins[filename] = {"git_blob": blob, "sha256": hashlib.sha256(raw).hexdigest(),
                          "source": BASE + filename}
    return dict(data), pins


def task_order(task):
    return (0, int(task), task) if task.isascii() and task.isdecimal() else (1, 0, task)


def common_tasks(panel, models):
    tasks = set(panel[models[0]])
    if not tasks or any(set(panel[m]) != tasks for m in models):
        raise ValueError("expected identical nonempty task coverage")
    return sorted(tasks, key=task_order)


def alive_tasks(panel, models, tasks, heldout):
    return {m: frozenset(t for t in tasks if all(
        value for trial, value in enumerate(panel[m][t]) if trial != heldout))
        for m in models}


def stop(models, tasks, alive, reveal, order):
    """Only accepts knowledge of visible outcomes and an explicit reveal callback."""
    lower = dict.fromkeys(models, 0)
    upper = {m: len(alive[m]) for m in models}
    initial_upper = upper.copy()
    if order == "task_interleave":
        traversal = ((m, t) for t in tasks for m in models if t in alive[m])
    elif order == "largest_initial_upper_first":
        blocks = sorted(models, key=lambda m: (-initial_upper[m], m))
        traversal = ((m, t) for m in blocks for t in tasks if t in alive[m])
    else:
        raise ValueError("unknown reveal order")

    a, b = models
    n = 0
    winner = None
    for model, task in traversal:
        n += 1
        if reveal(model, task):
            lower[model] += 1
        else:
            upper[model] -= 1
        if lower[a] > upper[b]:
            winner = a
            break
        if lower[b] > upper[a]:
            winner = b
            break
    return {"initial_upper": initial_upper, "reads": n, "lower": lower, "upper": upper,
            "winner": winner, "status": "strict-certificate" if winner else "no-distinct-certificate"}


def evaluate(data, pins):
    comparisons, headline = [], {}
    for domain, panel in sorted(data.items()):
        tasks = common_tasks(panel, MODELS)
        denominator = len(tasks)
        # Full oracle is independent of ordering and pruning.
        full = {m: sum(all(panel[m][t]) for t in tasks) for m in MODELS}
        for heldout in ROUNDS:
            for models in combinations(MODELS, 2):
                alive = alive_tasks(panel, models, tasks, heldout)
                direct = sum(map(len, alive.values()))
                top = max(full[m] for m in models)
                expected = [m for m in models if full[m] == top]

                def reveal(model, task):
                    return panel[model][task][heldout]

                scored = {order: stop(models, tasks, alive, reveal, order) for order in ORDERS}
                for row in scored.values():
                    agreement = row["winner"] == (expected[0] if len(expected) == 1 else None)
                    if not agreement or row["reads"] > direct:
                        raise ValueError("policy disagrees with full finite-cohort baseline")
                    if any(not row["lower"][m] <= full[m] <= row["upper"][m] for m in models):
                        raise ValueError("certified interval excluded actual complete score")
                    row["agrees_with_full"] = True
                comparisons.append({
                    "domain": domain, "heldout_repetition_zero_based": heldout, "pair": list(models),
                    "task_denominator": denominator, "full_passes": {m: full[m] for m in models},
                    "full_winners": expected, "full_outcome": "tie" if len(expected) == 2 else "distinct",
                    "all_task_fourth_only_reads": denominator * 2,
                    "direct_liveness_filtered_reads": direct, "policies": scored,
                })
        rows = [r for r in comparisons if r["domain"] == domain]

        def sums(part):
            return {
                "pairs": len(part),
                "all_task_fourth_only_reads": sum(r["all_task_fourth_only_reads"] for r in part),
                "direct_liveness_filtered_reads": sum(r["direct_liveness_filtered_reads"] for r in part),
                **{order: sum(r["policies"][order]["reads"] for r in part) for order in ORDERS},
            }

        headline[domain] = {
            "task_denominator": denominator, "full_passes": full,
            "four_heldout_rotations_total": sums(rows),
            "by_heldout_repetition": {str(i): sums([
                r for r in rows if r["heldout_repetition_zero_based"] == i]) for i in ROUNDS},
        }
    return {
        "source_commit": COMMIT, "sources": pins, "comparisons": comparisons,
        "all_comparisons": len(comparisons), "summary": headline,
        "full_ties": sum(r["full_outcome"] == "tie" for r in comparisons),
        "marginal_unit": "Logical reads of the single hidden repetition per pair; other three already observed",
        "preregistered_order": "task_interleave",
        "exploratory_order": "largest_initial_upper_first; frozen on visible-three features for each comparison",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, nargs="?")
    p.add_argument("--sources", action="store_true", help="print pinned filename and URL only")
    args = p.parse_args()
    if args.sources:
        for _, _, _, filename, _ in source_rows():
            print(filename + "\t" + BASE + filename)
        return
    if args.directory is None:
        p.error("provide the directory containing the six pinned public result files")
    try:
        result = evaluate(*retrieve(args.directory))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        p.exit(2, "cannot replay pinned result inputs: " + type(exc).__name__ + "\n")
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
