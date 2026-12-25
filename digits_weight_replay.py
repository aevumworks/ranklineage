"""Fixed public digits split: change evaluation weights, not predictions."""
import hashlib
from fractions import Fraction
import json

from rankdiff import compare_order, winners


def assess(support, hits):
    if len(support) != 10 or any(n <= 0 for n in support):
        raise ValueError('expected all ten digit classes')
    if not hits or any(len(h) != 10 or any(not 0 <= k <= n for k,n in zip(h,support))
                       for h in hits.values()):
        raise ValueError('invalid per-class correct count')
    baseline = {m: Fraction(sum(h),sum(support)) for m,h in hits.items()}
    results = []
    for digit in range(10):
        denominator = sum(support) + 9*support[digit]
        scores = {m: Fraction(sum(h)+9*h[digit], denominator) for m,h in hits.items()}
        results.append({'digit': digit, 'weight':10, 'weighted_count':denominator,
                        'scores':{m:str(v) for m,v in scores.items()},
                        'winners':winners(scores), **compare_order(baseline,scores)})
    return {'baseline':{m:str(v) for m,v in baseline.items()},
            'baseline_winners':winners(baseline), 'counterfactuals':results}


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from sklearn.linear_model import LogisticRegression
    from sklearn.neighbors import KNeighborsClassifier, NearestCentroid
    from sklearn.naive_bayes import GaussianNB
    from sklearn.svm import LinearSVC
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import accuracy_score, f1_score
    from sklearn.dummy import DummyClassifier

    X,y = load_digits(return_X_y=True)
    train,test = train_test_split(np.arange(len(y)), test_size=.3,
                                  random_state=42, stratify=y)
    models = {'dummy':DummyClassifier(strategy='most_frequent'),
              'knn3':KNeighborsClassifier(n_neighbors=3),
              'logistic':make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000,random_state=42)),
              'centroid':NearestCentroid(), 'gaussian_nb':GaussianNB(),
              'linear_svc':make_pipeline(StandardScaler(),LinearSVC(max_iter=5000,random_state=42)),
              'forest':RandomForestClassifier(n_estimators=100,random_state=42,n_jobs=1)}
    support = np.bincount(y[test], minlength=10).tolist()
    hits, predictions, metrics = {}, {}, {}
    for name,model in models.items():
        model.fit(X[train],y[train])
        p = model.predict(X[test])
        predictions[name] = p.tolist()
        hits[name] = [int(sum((p == y[test]) & (y[test] == digit))) for digit in range(10)]
        metrics[name] = {'accuracy':accuracy_score(y[test],p),
                         'macro_f1':f1_score(y[test],p,average='macro'),
                         'weighted_f1':f1_score(y[test],p,average='weighted')}
    report = assess(support,hits)
    # Independent row-level sklearn calculation for every weighted result.
    for case in report['counterfactuals']:
        weights = np.where(y[test] == case['digit'], 10, 1)
        for name,p in predictions.items():
            measured = accuracy_score(y[test], p, sample_weight=weights)
            if abs(measured - float(Fraction(case['scores'][name]))) > 1e-12:
                raise AssertionError('independent weighted score disagreement')
    def digest(value):
        return hashlib.sha256(json.dumps(value,separators=(',',':')).encode()).hexdigest()
    return {'sklearn':sklearn.__version__, 'numpy':np.__version__,
            'train_count':len(train),'test_count':len(test),
            'train_index_sha256':digest(train.tolist()),'test_index_sha256':digest(test.tolist()),
            'support':support,'hits':hits,'metrics':metrics,
            'prediction_sha256':{k:digest(v) for k,v in predictions.items()},**report}


if __name__ == '__main__':
    print(json.dumps(replay(),sort_keys=True,indent=2))
