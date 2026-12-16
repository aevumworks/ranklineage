"""Audit the pinned LexGLUE medium-model README micro-F1 correction offline."""
import argparse
import csv
from fractions import Fraction
import hashlib
from html.parser import HTMLParser
import io
from itertools import combinations
import json
from math import prod
from pathlib import Path
import re

from rankdiff import assess, compare_order, grid, load_rows, ranking, winners

PINNED = {
    "before": ("9ee7b728f7eb0f7f9897ebee2b5163c831a606bc",
               "bc4bf5de88fd820922c824daf1815779d2ad02ba",
               "67e63fda304e7d03739ae695cd08efe45fb070999bcdfece63c69093e873222e"),
    "corrected": ("974d725c647d3ac5c3e6fcf5eb674c979ae1f1ea",
                  "9097bf5aff218d5641e9426b0e8c681377297007",
                  "e7304b236a98d6a338650ff7cce763ab6d15b389f65f3cca8f74de5d89e55632"),
    "later": ("d640bfcf7bd11e1034b5aa85c03f3d6b7b17ef6c",
              "e91808b345d33cec9ca70ac70b714725dfc895cc",
              "f885bfdedaf33840856ef95610915b5f792b1073cec5e84d9f4c2367e276e6af"),
}
TASKS = ("ECtHR A", "ECtHR B", "SCOTUS", "EUR-LEX", "LEDGAR", "UNFAIR-ToS", "CaseHOLD")
MODELS = ("BERT", "BigBird", "CaseLaw-BERT", "DeBERTa", "Legal-BERT", "Longformer", "RoBERTa")
BASELINE = "TFIDF+SVM"
SECTION = re.compile(r"^#### Medium-sized .+ Models \[2\][^\S\n]*$", re.M)
NEXT = re.compile(r"^#{1,4} ", re.M)
TABLE = re.compile(r"<table>\s*(.*?)\s*</table>", re.S)
DECIMAL = r"[0-9]{1,3}\.[0-9]"


class RowCells(HTMLParser):
    """Recover these pinned rows by their closing tr, not by missing openings."""

    def __init__(self):
        super().__init__()
        self.cell = None
        self.row = []
        self.rows = []

    def handle_starttag(self, tag, attrs):
        if tag == "td":
            if self.cell is not None:
                raise ValueError("overlapping table cells")
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
        elif data.strip():
            raise ValueError("unexpected text outside table cell")

    def handle_endtag(self, tag):
        if tag == "td":
            if self.cell is None:
                raise ValueError("table cell closed without opening")
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr":
            if self.cell is not None or len(self.row) != len(TASKS) + 1:
                raise ValueError("incomplete or ragged table row")
            self.rows.append(tuple(self.row))
            self.row = []


def extract(readme):
    headings = list(SECTION.finditer(readme))
    if len(headings) != 1:
        raise ValueError("expected exactly one medium-sized model section")
    start = headings[0].end()
    ending = NEXT.search(readme, start)
    region = readme[start:ending.start() if ending else len(readme)]
    tables = TABLE.findall(region)
    if len(tables) != 1:
        raise ValueError("expected one medium-model HTML table")
    parser = RowCells()
    parser.feed(tables[0])
    parser.close()
    if parser.cell is not None or parser.row:
        raise ValueError("unclosed table row or cell")
    if parser.rows[:2] != [
        ("Dataset", *TASKS),
        ("Model", *("μ-F1 / m-F1",) * len(TASKS)),
    ]:
        raise ValueError("unexpected task or micro/macro header")
    result = {}
    for model, *cells in parser.rows[2:]:
        if model in result or model not in (*MODELS, BASELINE):
            raise ValueError("unknown or duplicated medium-model row: " + model)
        for task, cell in zip(TASKS, cells):
            if model == BASELINE and task == "CaseHOLD" and cell == "n/a":
                continue
            pattern = DECIMAL if task == "CaseHOLD" else rf"{DECIMAL} / {DECIMAL}"
            if not re.fullmatch(pattern, cell):
                raise ValueError(f"unexpected score cell: {model} / {task}")
            micro = cell.split(" / ")[0]
            if Fraction(micro) > 100:
                raise ValueError("micro-F1 must be within 0–100")
            result.setdefault(model, {})[task] = micro
    if set(result) != {*MODELS, BASELINE}:
        raise ValueError("medium-model roster changed")
    expected = set(TASKS)
    if any(set(result[model]) != expected for model in MODELS):
        raise ValueError("incomplete data in the seven-model balanced cohort")
    if set(result[BASELINE]) != expected - {"CaseHOLD"}:
        raise ValueError("unexpected baseline coverage")
    return result


def read_pinned(path, role):
    commit, blob, digest = PINNED[role]
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != digest:
        raise ValueError(f"{role} README SHA-256 mismatch for {commit}")
    git_bytes = f"blob {len(data)}\x00".encode("ascii") + data
    if hashlib.sha1(git_bytes, usedforsecurity=False).hexdigest() != blob:
        raise ValueError(f"{role} README Git blob ID mismatch")
    return extract(data.decode("utf-8"))


def normalize(table):
    stream = io.StringIO(newline="")
    rows = csv.writer(stream, lineterminator="\n")
    rows.writerow(("model", "stage", "phase", "episode", "warmup_ticks", "score"))
    for model in MODELS:
        for task in TASKS:
            # Interface placeholders, not real episodes or warmup records.
            rows.writerow((model, task, "micro-f1", "reported", 0, table[model][task]))
    return stream.getvalue()


def cells_for(task, table, roster=MODELS):
    return {model: Fraction(table[model][task]) for model in roster}


def multiset(table, model):
    return sorted(Fraction(table[model][task]) for task in TASKS)


def leaders_by_task(task, snapshots, roster):
    return {role: winners(cells_for(task, table, roster)) for role, table in snapshots.items()}


def weight_path(table, task):
    """Exact top-cohort transitions for task weight 1+lambda, lambda >= 0."""
    base = {model: sum(multiset(table, model)) for model in MODELS}
    slope = cells_for(task, table)
    roots = {Fraction(0)}
    for a, b in combinations(MODELS, 2):
        if slope[a] != slope[b]:
            x = (base[b] - base[a]) / (slope[a] - slope[b])
            if x > 0:
                roots.add(x)
    events = []
    ordered = sorted(roots)
    for i, x in enumerate(ordered):
        following = (x + ordered[i + 1]) / 2 if i + 1 < len(ordered) else x + 1
        lead_at = winners({m: base[m] + x * slope[m] for m in MODELS})
        lead_after = winners({m: base[m] + following * slope[m] for m in MODELS})
        if i == 0 or lead_at != events[-1]["after"] or lead_after != events[-1]["after"]:
            events.append({"extra_weight": str(x), "task_weight_vs_each_other": str(1 + x),
                           "at": lead_at, "after": lead_after})
    return events


def analysis(snapshots):
    old, new, later = (snapshots[role] for role in PINNED)
    if new != later:
        raise ValueError("later control does not preserve the scoped per-task micro-F1 table")
    if old[BASELINE] != new[BASELINE]:
        raise ValueError("comparison baseline changed")
    documents = {role: normalize(table) for role, table in snapshots.items()}
    inputs = {role: load_rows(io.StringIO(data)) for role, data in documents.items()}
    change = assess(inputs["before"], inputs["corrected"], "micro-f1", with_omissions=False)
    control = assess(inputs["corrected"], inputs["later"], "micro-f1", with_omissions=False)
    aggregates = {}
    for method in ("arithmetic", "harmonic", "geometric"):
        ranks = {}
        for role, tab in snapshots.items():
            if method == "geometric":
                # A common positive seventh root cannot alter order.
                ranks[role] = {m: prod(multiset(tab, m)) for m in MODELS}
            else:
                ranks[role] = ranking(grid(inputs[role], "micro-f1"), method, MODELS)
        aggregates[method] = {
            "winners": {role: winners(r) for role, r in ranks.items()},
            "before_vs_corrected": compare_order(ranks["before"], ranks["corrected"]),
            "corrected_vs_later": compare_order(ranks["corrected"], ranks["later"]),
        }
    return ({
        "scope": "Medium-sized section; seven complete rows; first displayed F1 only",
        "source_pins": {role: dict(commit=commit, readme_git_blob=blob, readme_sha256=digest,
                                  normalized_csv_sha256=hashlib.sha256(
                                      documents[role].encode("utf-8")).hexdigest())
                        for role, (commit, blob, digest) in PINNED.items()},
        "cohort": list(MODELS),
        "matched_cells": change["rows"],
        "changed_matched_cells_by_task": {
            task: sum(old[m][task] != new[m][task] for m in MODELS) for task in TASKS
        },
        "scoped_scotus_eurlex_columns_are_an_exact_value_swap": all(
            old[m]["SCOTUS"] == new[m]["EUR-LEX"] and
            old[m]["EUR-LEX"] == new[m]["SCOTUS"] for m in MODELS),
        "later_control_cells": control["rows"],
        "every_model_task_score_multiset_unchanged": all(
            multiset(old, model) == multiset(new, model) for model in MODELS),
        "fixed_roster_aggregates": aggregates,
        "two_task_recommendations": {
            task: {
                "seven_complete_rows": leaders_by_task(task, snapshots, MODELS),
                "eight_rows_with_task_score": leaders_by_task(task, snapshots, (*MODELS, BASELINE)),
                "before_vs_corrected": compare_order(cells_for(task, old), cells_for(task, new)),
                "corrected_vs_later": compare_order(cells_for(task, new), cells_for(task, later)),
            } for task in ("SCOTUS", "EUR-LEX")
        },
        "weight_sensitivity": {
            "task": "SCOTUS",
            "rule": "arithmetic with all other task weights 1; SCOTUS weight 1+extra_weight",
            "seven_complete_rows": {role: weight_path(table, "SCOTUS")
                                    for role, table in snapshots.items()},
        },
    }, documents)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("before", type=Path)
    ap.add_argument("corrected", type=Path)
    ap.add_argument("later", type=Path)
    ap.add_argument("--csv-dir", type=Path, help="write normalized CSVs into an existing directory")
    args = ap.parse_args()
    try:
        snapshots = {role: read_pinned(getattr(args, role), role) for role in PINNED}
        report, documents = analysis(snapshots)
        if args.csv_dir is not None:
            for role, document in documents.items():
                # Do not silently overwrite a previously frozen normalization.
                with (args.csv_dir / f"lexglue-{role}.csv").open("x", encoding="utf-8", newline="") as f:
                    f.write(document)
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        ap.exit(2, f"cannot reproduce LexGLUE: {exc}\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
