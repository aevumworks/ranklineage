"""Fixed public digits held-out predictions, compare fold and pooled binary F1."""
import hashlib
import json
from fractions import Fraction

from fold_f1 import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split, StratifiedKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier, NearestCentroid
    from sklearn.naive_bayes import GaussianNB
    from sklearn.svm import LinearSVC
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.dummy import DummyClassifier
    from sklearn.metrics import f1_score
    X, y = load_digits(return_X_y=True)
    train, test = train_test_split(np.arange(len(y)), test_size=.3,
                                   random_state=42, stratify=y)
    models = {"dummy": DummyClassifier(strategy="most_frequent"),
              "knn3": KNeighborsClassifier(n_neighbors=3),
              "logistic": make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)),
              "centroid": NearestCentroid(), "gaussian_nb": GaussianNB(),
              "linear_svc": make_pipeline(StandardScaler(), LinearSVC(max_iter=5000, random_state=42)),
              "forest": RandomForestClassifier(n_estimators=100, random_state=42, n_jobs=1)}
    predictions = {k: m.fit(X[train], y[train]).predict(X[test]) for k, m in models.items()}
    truth = y[test]
    def digest(seq):
        return hashlib.sha256(json.dumps(seq, separators=(",", ":")).encode()).hexdigest()
    cases = []
    for k in (5, 10, 20):
        groups = [b for _, b in StratifiedKFold(n_splits=k, shuffle=True, random_state=42).split(
            np.zeros(len(test)), truth)]
        assert sorted(np.concatenate(groups).tolist()) == list(range(len(test)))
        for digit in range(10):
            folds = []
            for i, indices in enumerate(groups):
                positive = truth[indices] == digit
                counts = {}
                for name, pred in predictions.items():
                    chosen = pred[indices] == digit
                    counts[name] = {"tp": int(sum(positive & chosen)), "fp": int(sum(~positive & chosen))}
                folds.append({"id": str(i), "positive": int(sum(positive)),
                              "negative": int(sum(~positive)), "models": counts})
            case = assess(folds)
            # Independent native sklearn reference for every score.
            for name, pred in predictions.items():
                reference = f1_score(truth == digit, pred == digit, zero_division=0)
                mean = np.mean([f1_score(truth[i] == digit, pred[i] == digit, zero_division=0)
                                for i in groups])
                assert abs(reference - float(Fraction(case["pooled"][name]))) < 1e-12
                assert abs(mean - float(Fraction(case["equal_fold"][name]))) < 1e-12
            cases.append({"folds": k, "digit": digit, "partition_sha256": digest([x.tolist() for x in groups]),
                          **case})
    return {"sklearn": sklearn.__version__, "numpy": np.__version__,
            "test_index_sha256": digest(test.tolist()),
            "prediction_sha256": {k: digest(v.tolist()) for k, v in predictions.items()},
            "cases": cases}


if __name__ == "__main__":
    print(json.dumps(replay(), sort_keys=True, indent=2))
