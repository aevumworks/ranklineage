"""Minimum strict top-1 proof size inside each published acquisition (no raw logs)."""
import argparse
from itertools import combinations
import json
from pathlib import Path

from replay import COMMIT, DOMAINS, MODELS, ORDERS, ROUNDS, source_rows
from top1_replay import summarize


def require(ok, what):
    if not ok:
        raise ValueError(what)


def counts(values, models):
    require(isinstance(values, dict) and values.keys() == set(models) and
            all(type(n) is int and n >= 0 for n in values.values()), "invalid count map")


def minimum(initial_upper, lower, upper, winner):
    """Exact in-acquisition minimum; choose the largest optimal winner count."""
    require(isinstance(initial_upper, dict) and len(initial_upper) >= 2 and
            winner in initial_upper, "invalid roster or winner")
    for bounds in (initial_upper, lower, upper):
        counts(bounds, initial_upper)
    require(all(lower[m] <= upper[m] <= initial_upper[m] for m in initial_upper),
            "inconsistent score bounds")
    rivals = initial_upper.keys() - {winner}
    require(lower[winner] > max(upper[m] for m in rivals), "not a strict certificate")
    # k winner positives force at least (U_m-k+1)+ negatives per rival.
    # Each increase in k pays for itself until all such terms vanish.
    k = min(lower[winner], 1 + max(initial_upper[m] for m in rivals))
    failures = {m: max(0, initial_upper[m] - k + 1) for m in rivals}
    return {"size": k + sum(failures.values()), "winner_passes": k, "rival_failures": failures}


def index(rows, pairs=False):
    out = {}
    for row in rows:
        d, i = row["domain"], row["heldout_repetition_zero_based"]
        key = (d, i, tuple(row["pair"]) if pairs else MODELS)
        require(type(i) is int and d in DOMAINS and i in ROUNDS and key not in out,
                "invalid or duplicate scope")
        require(type(row["task_denominator"]) is int and row["task_denominator"] == DOMAINS[d]
                and set(row["policies"]) == set(ORDERS), "unexpected denominator or orders")
        counts(row["full_passes"], key[2])
        out[key] = row
    expected = list(combinations(MODELS, 2)) if pairs else [MODELS]
    require(out.keys() == {(d, i, ms) for d in DOMAINS for i in ROUNDS for ms in expected},
            "incomplete scope coverage")
    return out


def check(run, initial, full, field):
    proof = minimum(initial, run["lower"], run["upper"], run["winner"])
    require(run["status"] == "strict-certificate" and
            all(run["lower"][m] <= full[m] <= run["upper"][m] for m in initial),
            "inconsistent status or full scores")
    reads = {m: run["lower"][m] + initial[m] - run["upper"][m] for m in initial}
    require(type(run[field]) is int and run[field] == sum(reads.values()), "read tally mismatch")
    return proof, reads


def scope(top, pairs, d, i):
    full = top["full_passes"]
    initial, policies = {}, {}
    for order in ORDERS:
        per_model = {m: [] for m in MODELS}
        for ms in combinations(MODELS, 2):
            pair = pairs[d, i, ms]
            run = pair["policies"][order]
            start = run["initial_upper"]
            counts(start, ms)
            for m in ms:
                require(initial.setdefault(m, start[m]) == start[m] <= DOMAINS[d],
                        "inconsistent initial upper")
            _, reads = check(run, start, full, "reads")
            require(pair["full_passes"] == {m: full[m] for m in ms}
                    and pair["full_winners"] == [run["winner"]] and run["agrees_with_full"] is True
                    and pair["full_outcome"] == "distinct"
                    and pair["direct_liveness_filtered_reads"] == sum(start.values())
                    and pair["all_task_fourth_only_reads"] == len(ms) * DOMAINS[d],
                    "pair comparison mismatch")
            for m in ms:
                per_model[m].append(reads[m])
        policy = top["policies"][order]
        # Both traversals read prefixes of the same within-model task order.
        require(policy["all_pairs_shared_cache"] == {
            "unique_reads": sum(map(max, per_model.values())),
            "logical_reads_without_cache": sum(map(sum, per_model.values())),
        }, "pair cache mismatch")
        run = policy["top1"]
        proof, _ = check(run, initial, full, "unique_reads")
        require(top["full_winners"] == [run["winner"]], "top-1 winner mismatch")
        policies[order] = dict(proof, unique_reads=run["unique_reads"], winner=run["winner"])
    require(top["direct_filtered_unique_reads"] == sum(initial.values()) and
            top["unfiltered_unique_reads"] == len(MODELS) * DOMAINS[d], "roster budget mismatch")
    return {"domain": d, "heldout_repetition_zero_based": i,
            "initial_upper": initial, "policies": policies}


def audit(pair_report, top_report):
    try:
        require(pair_report["source_commit"] == top_report["source_commit"] == COMMIT and
                {name: row["git_blob"] for name, row in pair_report["sources"].items()}
                == {name: blob for _, _, _, name, blob in source_rows()}, "source pin mismatch")
        pairs = index(pair_report["comparisons"], pairs=True)
        tops = index(top_report["rows"])
        require(pair_report["all_comparisons"] == len(pairs) and pair_report["full_ties"] == 0
                and top_report["strict_winners_confirmed_against_full"] == len(tops)
                and top_report["top_ties_retained"] == 0, "strict study counts mismatch")
        rows = [scope(tops[d, i, MODELS], pairs, d, i) for d in DOMAINS for i in ROUNDS]
        for d in DOMAINS:
            part = [tops[d, i, MODELS] for i in ROUNDS]
            require(all(t["full_passes"] == pair_report["summary"][d]["full_passes"] for t in part)
                    and top_report["domains"][d] == summarize(part), "domain summary mismatch")
        require(top_report["total"] == summarize(top_report["rows"]), "total summary mismatch")
    except (KeyError, TypeError, AttributeError) as exc:
        raise ValueError("malformed study reports") from exc
    totals = {o: {k: sum(r["policies"][o][k] for r in rows) for k in ("size", "unique_reads")}
              for o in ORDERS}
    return {"source_commit": COMMIT, "rows": rows, "totals": totals,
            "scope": "Minimum subset counts from reported aggregates, not authenticated task "
                     "identities, a full-panel hindsight optimum, or acquisition savings."}


def main():
    base = Path(__file__).resolve().parent
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--pairs", type=Path, default=base / "observed.json")
    cli.add_argument("--top1", type=Path, default=base / "top1-observed.json")
    args = cli.parse_args()
    try:
        report = audit(json.loads(args.pairs.read_bytes()), json.loads(args.top1.read_bytes()))
    except (OSError, ValueError) as exc:
        cli.error(str(exc))
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
