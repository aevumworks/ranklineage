"""Measure empirical ECE bin dependence with fixed real Digits KNN forecasts."""
from fractions import Fraction
import hashlib
import json

from probability_brier_receipt import assess

BINS=(1,2,4,8,16,32)
NEIGHBORS=(3,11)


def replay():
    import numpy as np
    import sklearn
    from sklearn.datasets import load_digits
    from sklearn.model_selection import train_test_split
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.metrics import brier_score_loss
    x,y=load_digits(return_X_y=True)
    train,test=train_test_split(np.arange(len(y)),test_size=.3,random_state=42,stratify=y)
    probs=[KNeighborsClassifier(n_neighbors=k,n_jobs=1).fit(x[train],y[train]).predict_proba(x[test])
           for k in NEIGHBORS]
    votes=[np.rint(p*k).astype(int) for p,k in zip(probs,NEIGHBORS)]
    assert all(np.array_equal(v/k,p) for k,v,p in zip(NEIGHBORS,votes,probs))
    rows=[]
    for digit in range(10):
        truth=y[test]==digit
        values=[[Fraction(int(v),k) for v in vote[:,digit]]
                for vote,k in zip(votes,NEIGHBORS)]
        report=assess([{'id':str(int(i)),'truth':bool(t),'a':str(a),'b':str(b)}
                       for i,t,a,b in zip(test,truth,*values)],ece_bins=BINS)
        # Independent floating weighted means by integer bin index,
        # with exact vote-derived membership, not the receipt's summation.
        for group in report['ece_equal_width']:
            n=group['bins']
            for j,prefix in enumerate(('a','b')):
                vote=votes[j][:,digit];k=NEIGHBORS[j]
                index=np.minimum(n-1,(vote*n)//k)
                count=np.bincount(index,minlength=n)
                occupied=count>0
                predicted=np.bincount(index,weights=probs[j][:,digit],minlength=n)
                observed=np.bincount(index,weights=truth.astype(float),minlength=n)
                independent=float(np.sum(count[occupied]*np.abs(
                    predicted[occupied]/count[occupied]-observed[occupied]/count[occupied]))/len(test))
                assert abs(independent-float(Fraction(group[prefix+'_ece'])))<1e-12
                assert int(occupied.sum())==group[prefix+'_occupied_bins']
                assert abs(float(brier_score_loss(truth,probs[j][:,digit]))-float(Fraction(report[prefix+'_brier'])))<1e-12
        rows.append({'digit':digit,**report})
    digest=lambda a:hashlib.sha256(json.dumps(a.tolist(),separators=(',',':')).encode()).hexdigest()
    return {'sklearn':sklearn.__version__,'numpy':np.__version__,'rows':len(test),
            'test_index_sha256':digest(test),'knn':list(NEIGHBORS),'bins':list(BINS),
            'vote_sha256':[digest(v) for v in votes],'groups':rows}


if __name__=='__main__':print(json.dumps(replay(),sort_keys=True,indent=2))
