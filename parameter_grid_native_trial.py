"""Capture actual native lookup outcomes for one bounded, ordered sweep."""
import json
from itertools import product

GRID = [{"a": [0, 1], "b": [False, True]}, {}, {"a": [9], "k": [None, "x"]}]
INDICES = (-9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 3, 4, 5, 6, 7, 8)
PLAN = {"grid": GRID, "queries": [{"id": f"index-{i}", "index": i} for i in INDICES]}


def record(index, getter):
    try:
        value = getter[index]
    except IndexError:
        return {"id": f"index-{index}", "status": "out-of-range", "value": None}
    return {"id": f"index-{index}", "status": "returned", "value": value}


def entries():
    return [dict(zip(sorted(block), vals)) for block in GRID
            for vals in product(*(block[k] for k in sorted(block)))]


def explicit():
    return [record(i, entries()) for i in INDICES]


def capture():
    import sklearn
    from sklearn.model_selection import ParameterGrid
    native = ParameterGrid(GRID)
    # Iteration and direct lookup are separate behaviors.
    if list(native) != entries():
        raise AssertionError("iteration changed")
    return {"sklearn": sklearn.__version__, "plan": PLAN, "direct": [record(i, native) for i in INDICES]}


if __name__ == "__main__":
    print(json.dumps(capture(), sort_keys=True, indent=2))
