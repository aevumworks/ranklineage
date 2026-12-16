"""Replay a pinned, complete ClickBench Cold Run slice. No JS execution."""
import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from math import prod
from pathlib import Path

# SHA-256 of data.generated.js, in command-line argument order.
PINS = {
    "d6d1d0d23f04c953ddf77d943abb484e22cada49":
        "eb0899bbc704f232eb2c035fda7b7dca9200f27395f760778174504f03ab8990",
    "4c59db1af231d988da19bd57cc11f5cac8d5f0ea":
        "c71a520d86a1d842c75190553e399dc54a460eb7e58bccc65d2bb924f7372cae",
}
DEFAULT_CATEGORIES = {"elite", "production", "challenger", "retired"}
QUERIES = 43
OFFSET = Fraction(1, 100)  # seconds


def selected(item):
    tags = item.get("tags", [])
    return (item.get("machine") == "c6a.4xlarge"
            and item.get("cluster_size") == 1
            and item.get("hardware") == "cpu" and item.get("tuned") == "no"
            and "PostgreSQL compatible" in tags
            and not {"no-cold", "in-memory"}.intersection(tags))


def parse(text):
    """Accept the literal data wrapper only, not arbitrary JS or sparse runs."""
    prefix = "const data = "
    text = text.strip()
    if not text.startswith(prefix) or not text.endswith(";"):
        raise ValueError("expected ClickBench const data = [...];")
    data = json.loads(text[len(prefix):-1], parse_float=Fraction)
    if not isinstance(data, list):
        raise ValueError("expected array of systems")
    rows = {}
    for item in data:
        if not selected(item):
            continue
        name = item["system"]
        if name in rows:
            raise ValueError(f"ambiguous system identity: {name}")
        runs = item["result"]
        if (len(runs) != QUERIES or any(
                not isinstance(q, list) or len(q) != 3 or
                any(type(x) not in (int, Fraction) or x < 0 for x in q)
                for q in runs)):
            raise ValueError(f"{name}: need 43 complete nonnegative timing triples")
        startup = item.get("startup_time")
        if startup is not None and type(startup) not in (int, Fraction):
            raise ValueError(f"{name}: invalid startup time")
        rows[name] = item
    if not rows:
        raise ValueError("empty cohort")
    return rows


def load(path, revision=None):
    raw = Path(path).read_bytes()
    if revision is not None and sha256(raw).hexdigest() != PINS[revision]:
        raise ValueError(f"expected unmodified data.generated.js at {revision}")
    return parse(raw.decode("utf-8"))


def addition(item):
    startup = item.get("startup_time")
    if startup is None or startup <= 0 or item.get("query_time_includes_startup") == "yes":
        return 0
    return startup


def scores(rows, add_startup):
    """Order keys, not display scores. Smaller wins.

    Every system has the same 43 positive denominators (one per query).
    Cancel their product and omit the monotone 43rd root. Recompute the
    startup adjustment from each input, never backfill from a later run.
    """
    keys = {}
    for name, item in rows.items():
        extra = addition(item) if add_startup else 0
        keys[name] = prod(OFFSET + q[0] + extra for q in item["result"])
    return keys


def compare(left, right):
    if left.keys() != right.keys():
        raise ValueError("pair comparisons require the same roster")
    counts = dict(reversed=0, tied_then_strict=0, strict_then_tied=0,
                  tied_both=0, unchanged_strict=0)
    for a, b in combinations(left, 2):
        before = left[a] - left[b]
        after = right[a] - right[b]
        if not before:
            counts["tied_then_strict" if after else "tied_both"] += 1
        elif not after:
            counts["strict_then_tied"] += 1
        else:
            counts["reversed" if before * after < 0 else "unchanged_strict"] += 1
    return counts


def winners(keys):
    best = min(keys.values())
    return sorted(name for name, key in keys.items() if key == best)


def category_control(rows):
    """Same slice, changing only the category filter to the UI defaults."""
    subset = {k: row for k, row in rows.items() if row.get("category") in DEFAULT_CATEGORIES}
    if not subset:
        return {"systems": 0}
    before, after = scores(subset, False), scores(subset, True)
    return {"systems": len(subset), "old_rule_winners": winners(before),
            "new_rule_winners": winners(after), "change_rule": compare(before, after)}


def report(old, new):
    shared = sorted(old.keys() & new.keys())
    if len(shared) < 2:
        raise ValueError("need at least two shared systems")
    entered = sorted(new.keys() - old.keys())
    old_shared = {k: old[k] for k in shared}
    new_shared = {k: new[k] for k in shared}
    a, b = (scores(old_shared, rule) for rule in (False, True))
    c, d = (scores(new_shared, rule) for rule in (False, True))
    changed = [sum(q[i] != r[i] for k in shared
                   for q, r in zip(old[k]["result"], new[k]["result"]))
               for i in range(3)]
    full_new = {}
    for label, flag in (("old_rule", False), ("new_rule", True)):
        keys = scores(new, flag)
        full_new[label] = {
            "winners": winners(keys),
            "entrant_ranks": {k: 1 + sum(v < keys[k] for v in keys.values())
                              for k in entered},
        }
    return {
        "metric": "Cold Run, all categories (not the default or global board): "
                  "complete PostgreSQL-compatible single-node "
                  "c6a.4xlarge CPU untuned cohort without no-cold or in-memory",
        "roster": {"old": len(old), "new": len(new), "shared": len(shared),
                   "entered": entered, "exited": sorted(old.keys() - new.keys())},
        "shared_inputs": {
            "timings": len(shared) * QUERIES * 3, "changed_timings": sum(changed),
            "cold": len(shared) * QUERIES, "changed_cold": changed[0],
            "startup_adjustments_changed": [
                k for k in shared if addition(old[k]) != addition(new[k])],
            "startup_missing": {
                label: [k for k in shared if rows[k].get("startup_time") is None]
                for label, rows in (("old", old), ("new", new))
            },
        },
        "shared_winners": {
            "old_data_old_rule": winners(a), "old_data_new_rule": winners(b),
            "new_data_old_rule": winners(c), "new_data_new_rule": winners(d),
        },
        "shared_pairs": len(shared) * (len(shared) - 1) // 2,
        "shared_comparisons": {
            "change_rule_on_old_data": compare(a, b),
            "change_rule_on_new_data": compare(c, d),
            "change_data_under_old_rule": compare(a, c),
            "change_data_under_new_rule": compare(b, d),
            "change_both": compare(a, d),
        },
        "full_new": full_new,
        "default_categories_control": {
            "categories": sorted(DEFAULT_CATEGORIES),
            "old_data": category_control(old), "new_data": category_control(new),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("old")
    parser.add_argument("new")
    args = parser.parse_args()
    try:
        result = report(*(load(path, rev) for path, rev in zip((args.old, args.new), PINS)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    result["data_sha256_by_revision"] = PINS
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
