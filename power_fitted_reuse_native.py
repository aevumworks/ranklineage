"""Fit once on duplicate-valued columns, then compare divergent held-out columns."""
import json
import numpy as np
import sklearn,scipy
from sklearn.preprocessing import PowerTransformer
from power_fitted_reuse import FittedColumnReuse

def run():
    rng=np.random.default_rng(147)
    rows=[]
    for n,k,reps in ((48,5,3),(120,12,4),(256,8,2)):
        train=rng.normal(size=(n,k));train[:,0]=3;train[::7,1]=np.nan;train[:,2]=0;train[:,3]=-0.
        x=np.asfortranarray(np.tile(train,(1,reps)))
        before=x.tobytes()
        probe=rng.normal(size=(17,k));probe[:,0]=np.nan;probe[::5,1]=np.nan
        same=np.tile(probe,(1,reps))
        partial=same.copy();partial[:,k+2]=rng.normal(size=17)
        distinct=rng.normal(size=(17,k*reps));distinct[:,0]=np.nan;distinct[::5,1]=np.nan
        for std in (False,True):
            native=PowerTransformer(standardize=std,copy=True).fit(np.asfortranarray(x))
            compact=FittedColumnReuse(std).fit(x)
            if native.lambdas_.tobytes()!=compact.lambdas_.tobytes() or x.tobytes()!=before or compact.unique_training_columns_!=k:
                raise ValueError('fitted roster differs')
            for label,test,rounds in [('same',same,1),('partial',partial,2),('distinct',distinct,reps)]:
                orig=test.tobytes()
                expected=native.transform(np.asfortranarray(test))
                delivered=compact.transform(test)
                if delivered.tobytes()!=expected.tobytes() or test.tobytes()!=orig or compact.last_transform_rounds_!=rounds:
                    raise ValueError('inference bytes or scheduling differ')
                rows.append(dict(train_rows=n,features=k*reps,groups=k,standardize=std,case=label,rounds=rounds,exact=True))
    return dict(sklearn=sklearn.__version__,numpy=np.__version__,scipy=scipy.__version__,cases=rows)
if __name__=='__main__':print(json.dumps(run(),sort_keys=True,indent=2))
