"""Controlled full-rank ordinary least-squares endpoint acceptance."""
import itertools
import json
import warnings
import numpy as np
import sklearn
from sklearn.linear_model import Lars,LinearRegression

TOL=1e-8

def fixtures():
    for seed,scaled,intercept in itertools.product(range(24),(False,True),(False,True)):
        rng=np.random.default_rng(seed)
        X=rng.normal(size=(30,8))
        y=rng.normal(size=30)
        if scaled:
            X=X*np.linspace(.5,2,8)
        if intercept:
            X=X+np.linspace(-.7,.7,8)
            y=y+.4
        A=np.column_stack((np.ones(len(X)),X)) if intercept else X
        yield seed,scaled,intercept,X,y,A

def check(A,y,pred):
    beta,_,rank,_=np.linalg.lstsq(A,y,rcond=None)
    assert rank==A.shape[1]
    control=A@beta
    # A full endpoint must agree with uniquely determined training predictions
    # and have an orthogonal residual. Scope does not include partial paths.
    normalized=float(np.linalg.norm(pred-control)/max(1,np.linalg.norm(control)))
    orth=float(np.linalg.norm(A.T@(y-pred)) / max(1,np.linalg.norm(A)*np.linalg.norm(y)))
    gap=float(np.dot(y-pred,y-pred)-np.dot(y-control,y-control))
    return dict(prediction_relative_error=normalized,normal_equation_error=orth,
                excess_sse=gap,accepted=bool(normalized<=TOL and orth<=TOL))

def run():
    results=[]
    for seed,scaled,intercept,X,y,A in fixtures():
        for model in (Lars(fit_intercept=intercept),
                      LinearRegression(fit_intercept=intercept)):
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter("always")
                model.fit(X,y)
            r=check(A,y,model.predict(X))
            results.append(dict(seed=seed,scaled=scaled,intercept=intercept,model=type(model).__name__,
                                warnings=len(caught),**r))
    return dict(sklearn=sklearn.__version__,cases=len(results),
                different=sum(not r["accepted"] for r in results),
                rows=results)

if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True,allow_nan=False))
