"""Compare public native fit_transform on full and deduplicated panels."""
import json
import numpy as np
from sklearn.preprocessing import PowerTransformer
import sklearn,scipy
from power_column_reuse import transform

def cases():
    rng=np.random.default_rng(915)
    for n,k in ((48,5),(120,12),(256,8)):
        x=rng.normal(size=(n,k));x[:,0]=3;x[::7,1]=np.nan
        # Distinct source bits despite numeric equality (+0/-0).
        if k>=5:x[:,2]=0.;x[:,3]=-0.
        for reps in (1,3,6):
            # Duplicate order intentionally not all grouped.
            yield np.tile(x,(1,reps)),n,k,reps

def check():
    rows=[]
    for x,n,k,reps in cases():
        for order in ('C','F'):
            a=np.array(x,order=order,copy=True)
            before=a.tobytes()
            for standardize in (False,True):
                native=PowerTransformer(method='yeo-johnson',standardize=standardize,copy=True)
                expected=native.fit_transform(np.array(a,order='F',copy=True))
                actual,l,meta=transform(a,standardize)
                equal=expected.tobytes()==actual.tobytes() and native.lambdas_.tobytes()==l.tobytes()
                if not equal or before!=a.tobytes() or meta['unique']!=k:raise ValueError('native exact result or roster differs')
                rows.append(dict(rows=n,repeat=reps,order=order,standardize=standardize,exact=equal,**meta))
    return dict(sklearn=sklearn.__version__,numpy=np.__version__,scipy=scipy.__version__,cases=rows)
if __name__=='__main__':print(json.dumps(check(),sort_keys=True,indent=2))
