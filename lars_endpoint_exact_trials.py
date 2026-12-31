"""Compare actual native endpoints to binary64-exact rational controls."""
import json
import sklearn
from sklearn.linear_model import Lars,LinearRegression
from lars_endpoint_replay import fixtures,check
from lars_endpoint_exact import solve,check as exact_check

def main():
    results=[]
    for seed,scaled,intercept,X,y,A in fixtures():
        solved=solve(A.tolist(),y.tolist())
        for estimator in (Lars(fit_intercept=intercept),LinearRegression(fit_intercept=intercept)):
            pred=estimator.fit(X,y).predict(X)
            exact=exact_check(solved,pred.tolist())
            observed=check(A,y,pred)["accepted"]
            assert exact["accepted"]==observed
            results.append({"seed":seed,"scaled":scaled,"intercept":intercept,"model":type(estimator).__name__,**exact})
    return {"version":sklearn.__version__,"actual_fits":len(results),"different":sum(not r["accepted"] for r in results),"rows":results}

if __name__=="__main__":
    print(json.dumps(main(),sort_keys=True))
