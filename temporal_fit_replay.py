"""Actual scikit-learn forward splits under an irregular delayed-label contract."""
import json
from temporal_fit_receipt import audit


def replay():
    import sklearn
    from sklearn.model_selection import TimeSeriesSplit
    rows = {}
    t = 0
    for i in range(90):
        t += (1, 2, 7, 1, 3)[i % 5]
        # Fictional observation source. Some labels settle much later, even
        # when a row is far behind the test period by ordinal index.
        rows[i] = (t, t, t + (90 if i % 9 == 0 else 2))
    cases = []
    for gap in (0, 2, 5, 10):
        for fold, (a,b) in enumerate(TimeSeriesSplit(n_splits=4, test_size=12, gap=gap).split(list(rows)),1):
            train = {int(i): rows[int(i)] for i in a}
            test = {int(i): rows[int(i)] for i in b}
            cutoff = min(p for p,f,label in test.values())
            result = audit(train, test, cutoff)
            # Independent oracle from original integer indices and fixture
            # formula; not from the gate's output.
            expected = sum(rows[int(i)][2] > cutoff for i in a)
            if result["violations"]["train_label_after_fit"] != expected:
                raise RuntimeError("label readiness oracle disagreement")
            filtered = {i: row for i,row in train.items() if row[2] <= cutoff}
            repaired = audit(filtered, test, cutoff)
            if not repaired["matched"] or len(train) - len(filtered) != expected:
                raise RuntimeError("as-of roster did not match")
            cases.append({"gap_rows":gap,"fold":fold,
                          "train_rows":len(train),"test_rows":len(test),
                          "cutoff":cutoff,"unavailable_training_labels":expected,
                          "original_matched":result["matched"],
                          "ready_training_rows":len(filtered),"ready_roster_matched":True})
    expected_counts = [3,3,4,4, 3,3,4,3, 3,3,3,3, 2,2,3,2]
    if [case["unavailable_training_labels"] for case in cases] != expected_counts:
        raise RuntimeError("fixed fixture split counts changed")
    return {"sklearn":sklearn.__version__, "source_rows":len(rows),
            "cases":cases}


if __name__ == "__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
