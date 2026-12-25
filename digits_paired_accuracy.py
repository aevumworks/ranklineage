"""Replay two fixed classifiers and evaluate paired resampling sensitivity."""
import hashlib
import json
from paired_accuracy import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier
    X,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    models=[KNeighborsClassifier(n_neighbors=3),
            make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42))]
    predictions=[m.fit(X[train],y[train]).predict(X[test]) for m in models]
    a,b=(p==y[test] for p in predictions)
    observed=assess(int(sum(a&b)),int(sum(a&~b)),int(sum(~a&b)),int(sum(~a&~b)))
    ac,bc,n=observed["a_correct"],observed["b_correct"],len(test)
    # Feasible alternative joint tables with identical marginal scores.
    alt=[]
    for overlap in (min(ac,bc),max(0,ac+bc-n)):
        alt.append(assess(overlap,ac-overlap,bc-overlap,n-ac-bc+overlap))
    def digest(array):
        return hashlib.sha256(json.dumps(array.tolist(),separators=(",",":")).encode()).hexdigest()
    return {"sklearn":sklearn.__version__,"numpy":np.__version__,
            "models":["knn3","logistic"],"test_index_sha256":digest(test),
            "prediction_sha256":[digest(p) for p in predictions],
            "observed":observed,"counterfactual_same_marginals":alt}


if __name__=="__main__":
    print(json.dumps(replay(),sort_keys=True,indent=2))
