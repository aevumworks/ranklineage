"""Actual fixed sklearn digits probability forecasts under two monotone mappings."""
from fractions import Fraction
import hashlib
import json
from probability_brier_receipt import assess


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import roc_auc_score,average_precision_score,brier_score_loss
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    k=11
    proba=KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
    votes=np.rint(proba*k).astype(int)
    assert np.array_equal(votes/k,proba)
    groups=[]
    for digit in range(10):
        targets=y[test]==digit
        a=[Fraction(int(v),k) for v in votes[:,digit]]
        b=[Fraction(1,4)+p/2 for p in a]
        report=assess([{'id':str(int(i)),'truth':bool(t),'a':str(p),'b':str(q)} for i,t,p,q in zip(test,targets,a,b)])
        af,bf=map(lambda v:np.array([float(x) for x in v]),(a,b))
        auc=[float(roc_auc_score(targets,s)) for s in (af,bf)]
        ap=[float(average_precision_score(targets,s)) for s in (af,bf)]
        briers=[float(brier_score_loss(targets,s)) for s in (af,bf)]
        assert report['same_weak_order'] and report['same_threshold_half_decisions']
        assert abs(auc[0]-auc[1])<1e-12 and abs(ap[0]-ap[1])<1e-12
        assert max(abs(float(Fraction(report[key]))-score) for key,score in zip(('a_brier','b_brier'),briers))<1e-12
        groups.append({'digit':digit,**report,'auc':auc,'ap':ap,'sklearn_brier':briers})
    digest=lambda v:hashlib.sha256(json.dumps(v.tolist(),separators=(',',':')).encode()).hexdigest()
    return {'sklearn':sklearn.__version__,'numpy':np.__version__,'test_index_sha256':digest(test),'vote_sha256':digest(votes),
            'rows':len(test),'k':k,'groups':groups}


if __name__=='__main__':print(json.dumps(replay(),indent=2,sort_keys=True))
