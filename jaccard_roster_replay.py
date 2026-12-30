"""Run actual sklearn metrics on all three-row, three-label predictions."""
from fractions import Fraction
from itertools import product
import json
import math

from jaccard_roster_receipt import analyze, exact


def example():
    labels = ["a", "b", "c"]
    def rows(sets):
        return [{"id": str(i), "labels": v} for i, v in enumerate(sets)]
    plan = {"labels": labels, "truth": rows([["a"], labels, []]), "models": ["A", "B"],
            "average": "samples", "zero_division": 0}
    observations = [{"model": "A", "rows": rows([["a"], [], ["a"]])},
                    {"model": "B", "rows": rows([[], ["a", "b"], []])}]
    return plan, observations


def replay():
    import numpy as np
    import sklearn
    from sklearn.metrics import jaccard_score
    plan, observations = example()
    labels = plan["labels"]
    truth = {row["id"]: set(row["labels"]) for row in plan["truth"]}
    array = lambda rows: np.array([[label in rows[k] for label in labels] for k in truth], dtype=int)
    y = array(truth)
    checks = 0
    empty = 0
    for bits in product((0, 1), repeat=9):
        native = np.array(bits).reshape(3, 3)
        pred = {k: {label for label, use in zip(labels, v) if use} for k, v in zip(truth, native)}
        scores, count = exact(truth, pred)
        empty += count["empty_union_rows"] > 0
        for metric in ("micro", "samples"):
            for zero in (0, 1):
                actual = jaccard_score(y, native, average=metric, zero_division=zero)
                if not math.isclose(actual, float(scores[f"{metric}:{zero}"]), abs_tol=1e-12, rel_tol=0):
                    raise RuntimeError("native metric mismatch")
                checks += 1
    # All-empty inputs distinguish zero-division conventions at both scopes.
    zero = np.zeros((3, 3), dtype=int)
    no_labels = {k: set() for k in truth}
    values, _ = exact(no_labels, no_labels)
    for metric in ("micro", "samples"):
        for policy in (0, 1):
            if jaccard_score(zero, zero, average=metric, zero_division=policy) != float(values[f"{metric}:{policy}"]):
                raise RuntimeError("empty policy mismatch")
            checks += 1
    return {"sklearn": sklearn.__version__, "numpy": np.__version__, "native_checks": checks,
            "exhaustive_predictions": 512, "predictions_with_empty_union": empty,
            "example": analyze(plan, observations)}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
