"""Local evaluation acceptance: spreadsheet identifiers must survive before scoring."""
from collections import Counter
from fractions import Fraction
import io
import json

from class_probability_receipt import compare


def replay():
    import numpy as np
    import pandas as pd
    import openpyxl
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import accuracy_score

    x, y = load_digits(return_X_y=True)
    classes = [str(i) for i in range(10)]
    columns = [f"p{i}" for i in range(10)]
    cases = []
    for seed in range(4):
        train, test = train_test_split(np.arange(len(y)), test_size=.3,
                                       random_state=seed, stratify=y)
        for k in (3, 9):
            model = KNeighborsClassifier(n_neighbors=k, n_jobs=1).fit(x[train], y[train])
            votes = np.rint(model.predict_proba(x[test]) * k).astype(int)
            assert np.all(votes.sum(axis=1) == k)
            for start in (1000, 2**53 + 2):
                ids = [start + int(i) for i in range(len(test))]
                truth = pd.DataFrame({"id": ids, "label": y[test]})
                def artifact(keys, values):
                    return {"classes": classes,
                            "rows": [{"id": str(i), "probabilities": [str(Fraction(int(v), k)) for v in row]}
                                     for i, row in zip(keys, values)]}
                approved = artifact(ids, votes)
                baseline = float(accuracy_score(y[test], votes.argmax(axis=1)))
                for as_text in (False, True):
                    df = pd.DataFrame(votes, columns=columns)
                    df.insert(0, "id", [str(i) for i in ids] if as_text else ids)
                    buf = io.BytesIO()
                    df.to_excel(buf, index=False, engine="openpyxl")
                    buf.seek(0)
                    book = openpyxl.load_workbook(buf, read_only=True, data_only=True)
                    raw = list(book.active.values)[1:]
                    book.close()
                    actual_ids = [int(row[0]) for row in raw]
                    delivered_votes = np.array([row[1:] for row in raw], dtype=int)
                    assert np.array_equal(votes, delivered_votes)
                    counts = Counter(actual_ids)
                    missing = len(set(ids) - counts.keys())
                    duplicate = len(ids) - len(counts)
                    exact = actual_ids == ids
                    try:
                        receipt = compare(approved, artifact(actual_ids, delivered_votes))
                        receipt_matches = receipt["matches"]
                    except ValueError:
                        receipt_matches = False
                    observed = pd.DataFrame(delivered_votes, columns=columns)
                    observed.insert(0, "id", actual_ids)
                    joined = truth.merge(observed, on="id", how="inner")
                    naive = float(accuracy_score(joined["label"], joined[columns].to_numpy().argmax(axis=1)))
                    try:
                        truth.merge(observed, on="id", how="inner", validate="one_to_one")
                        uniqueness_gate = True
                    except pd.errors.MergeError:
                        uniqueness_gate = False
                    cases.append({"seed": seed, "k": k, "large_ids": start > 1000,
                                  "text_cells": as_text, "rows": len(ids), "joined_rows": len(joined),
                                  "missing_ids": missing, "duplicate_ids": duplicate,
                                  "exact_ids": exact, "receipt_matches": receipt_matches,
                                  "one_to_one_passes": uniqueness_gate,
                                  "votes_unchanged": True, "approved_accuracy": baseline,
                                  "unvalidated_join_accuracy": naive})
    return {"pandas": pd.__version__, "openpyxl": openpyxl.__version__,
            "sklearn": sklearn.__version__, "numpy": np.__version__, "cases": cases}


if __name__ == "__main__":
    print(json.dumps(replay(), indent=2, sort_keys=True))
